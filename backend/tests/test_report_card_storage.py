from collections.abc import AsyncIterator
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel, select

from courses.models import Course
from report_cards.models import ReportCard, ReportCardBatch
from report_cards.schemas import AcademicPeriod, IndividualReport, ProcessedBatch
from report_cards.services import (
    DuplicateReportCardBatch,
    DuplicateReportCardBatches,
    derive_pdf_password,
    persist_processed_batch,
    persist_processed_batches,
)

pytestmark = pytest.mark.anyio


def _read_protected_pdf(path: Path, password: str) -> int:
    reader = PdfReader(path)
    assert reader.is_encrypted
    assert reader.decrypt(password)
    return len(reader.pages)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def _make_individual_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.add_blank_page(width=612, height=792)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def _encrypt_for_storage(pdf_bytes: bytes) -> bytes:
    reader = PdfReader(BytesIO(pdf_bytes))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt("sje20251", algorithm="AES-128")
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@pytest.fixture
async def session_factory(
    tmp_path: Path,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'reports.db'}")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    yield async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    await engine.dispose()


async def test_persists_batch_and_disambiguates_homonyms(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    processed = ProcessedBatch(
        academic_period=AcademicPeriod("Agrimensura", "I1SJITAGM1", 2025, 1),
        reports=(
            IndividualReport(
                "Ana Silva", _encrypt_for_storage(_make_individual_pdf()), "I1SJITAGM1"
            ),
            IndividualReport(
                "Ana Silva", _encrypt_for_storage(_make_individual_pdf()), "I1SJITAGM1"
            ),
            IndividualReport(
                "João Souza",
                _encrypt_for_storage(_make_individual_pdf()),
                "I1SJITAGM1",
            ),
        ),
    )

    async with session_factory() as session:
        course = Course(name="Agrimensura", normalized_name="agrimensura")
        session.add(course)
        await session.flush()
        batch = await persist_processed_batch(
            session, processed, course, tmp_path / "storage"
        )
        assert batch.id is not None
        cards = list(
            await session.scalars(
                select(ReportCard).where(ReportCard.batch_id == batch.id)
            )
        )

    assert [card.display_name for card in cards] == [
        "Ana Silva (1)",
        "Ana Silva (2)",
        "João Souza",
    ]
    assert all((tmp_path / "storage" / card.storage_key).is_file() for card in cards)
    assert all(
        _read_protected_pdf(
            tmp_path / "storage" / card.storage_key,
            derive_pdf_password(2025, 1),
        )
        for card in cards
    )
    assert not list((tmp_path / "storage" / ".staging").iterdir())


async def test_duplicate_academic_period_rolls_back_and_keeps_original_files(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    storage_dir = tmp_path / "storage"
    processed = ProcessedBatch(
        academic_period=AcademicPeriod("Agrimensura", "I1SJITAGM1", 2025, 1),
        reports=(
            IndividualReport(
                "Ana Silva", _encrypt_for_storage(_make_individual_pdf()), "I1SJITAGM1"
            ),
        ),
    )

    async with session_factory() as session:
        course = Course(name="Agrimensura", normalized_name="agrimensura")
        session.add(course)
        await session.flush()
        first_batch = await persist_processed_batch(
            session, processed, course, storage_dir
        )
        first_card = await session.scalar(select(ReportCard))
        assert first_card is not None
        first_path = storage_dir / first_card.storage_key
        original_contents = first_path.read_bytes()

        with pytest.raises(DuplicateReportCardBatch):
            await persist_processed_batch(session, processed, course, storage_dir)

        batches = list(await session.scalars(select(ReportCardBatch)))
        cards = list(await session.scalars(select(ReportCard)))

    assert len(batches) == 1
    assert batches[0].id == first_batch.id
    assert len(cards) == 1
    assert first_path.read_bytes() == original_contents
    assert not list((storage_dir / ".staging").iterdir())


async def test_storage_failure_leaves_no_database_records_or_partial_files(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    storage_dir = tmp_path / "storage"
    processed = ProcessedBatch(
        academic_period=AcademicPeriod("Agrimensura", "I1SJITAGM1", 2025, 1),
        reports=(
            IndividualReport(
                "Ana Silva", _encrypt_for_storage(_make_individual_pdf()), "I1SJITAGM1"
            ),
        ),
    )

    from report_cards import services

    def fail_while_writing(
        staging_dir: Path,
        staged_paths: list[tuple[Path, Path]],
        _processed: ProcessedBatch,
    ) -> None:
        staging_dir.mkdir(parents=True)
        staged_paths[0][0].write_bytes(b"partial file")
        raise OSError("simulated storage failure")

    monkeypatch.setattr(services, "_write_staged_files", fail_while_writing)

    async with session_factory() as session:
        course = Course(name="Agrimensura", normalized_name="agrimensura")
        session.add(course)
        await session.flush()
        with pytest.raises(OSError, match="simulated storage failure"):
            await persist_processed_batch(session, processed, course, storage_dir)
        assert list(await session.scalars(select(ReportCardBatch))) == []
        assert list(await session.scalars(select(ReportCard))) == []

    assert not list(storage_dir.rglob("*.pdf"))


async def test_commit_failure_removes_moved_files_and_rolls_back_records(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    storage_dir = tmp_path / "storage"
    processed = ProcessedBatch(
        academic_period=AcademicPeriod("Agrimensura", "I1SJITAGM1", 2025, 1),
        reports=(
            IndividualReport(
                "Ana Silva", _encrypt_for_storage(_make_individual_pdf()), "I1SJITAGM1"
            ),
        ),
    )

    async with session_factory() as session:
        course = Course(name="Agrimensura", normalized_name="agrimensura")
        session.add(course)
        await session.flush()

        async def fail_commit() -> None:
            raise OSError("simulated database commit failure")

        monkeypatch.setattr(session, "commit", fail_commit)
        with pytest.raises(OSError, match="simulated database commit failure"):
            await persist_processed_batch(session, processed, course, storage_dir)

    async with session_factory() as session:
        assert list(await session.scalars(select(ReportCardBatch))) == []
        assert list(await session.scalars(select(ReportCard))) == []
    assert not list(storage_dir.rglob("*.pdf"))


async def test_multi_batch_partial_duplicate_is_atomic(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    storage_dir = tmp_path / "storage"
    processed = (
        ProcessedBatch(
            AcademicPeriod("Agrimensura", "I1SJITAGM1", 2025, 1),
            (
                IndividualReport(
                    "Ana", _encrypt_for_storage(_make_individual_pdf()), "I1SJITAGM1"
                ),
            ),
        ),
        ProcessedBatch(
            AcademicPeriod("Agrimensura", "I2SJITAGM1", 2025, 1),
            (
                IndividualReport(
                    "Bia", _encrypt_for_storage(_make_individual_pdf()), "I2SJITAGM1"
                ),
            ),
        ),
    )
    async with session_factory() as session:
        course = Course(name="Agrimensura", normalized_name="agrimensura")
        session.add(course)
        await session.flush()
        await persist_processed_batch(session, processed[1], course, storage_dir)
        with pytest.raises(DuplicateReportCardBatches):
            await persist_processed_batches(session, processed, course, storage_dir)
        batches = list(await session.scalars(select(ReportCardBatch)))
        cards = list(await session.scalars(select(ReportCard)))
    assert len(batches) == 1
    assert batches[0].class_name == "I2SJITAGM1"
    assert len(cards) == 1
    assert len(list(storage_dir.rglob("*.pdf"))) == 1


async def test_multi_batch_commit_failure_removes_all_files_and_records(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    storage_dir = tmp_path / "storage"
    processed = (
        ProcessedBatch(
            AcademicPeriod("Agrimensura", "I1SJITAGM1", 2025, 1),
            (
                IndividualReport(
                    "Ana", _encrypt_for_storage(_make_individual_pdf()), "I1SJITAGM1"
                ),
            ),
        ),
        ProcessedBatch(
            AcademicPeriod("Agrimensura", "I2SJITAGM1", 2025, 1),
            (
                IndividualReport(
                    "Bia", _encrypt_for_storage(_make_individual_pdf()), "I2SJITAGM1"
                ),
            ),
        ),
    )
    async with session_factory() as session:
        course = Course(name="Agrimensura", normalized_name="agrimensura")
        session.add(course)
        await session.flush()

        async def fail_commit() -> None:
            raise OSError("simulated database commit failure")

        monkeypatch.setattr(session, "commit", fail_commit)
        with pytest.raises(OSError, match="simulated database commit failure"):
            await persist_processed_batches(session, processed, course, storage_dir)

    async with session_factory() as session:
        assert list(await session.scalars(select(ReportCardBatch))) == []
        assert list(await session.scalars(select(ReportCard))) == []
    assert not list(storage_dir.rglob("*.pdf"))
