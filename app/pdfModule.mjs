import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { PDFExtract }  = require('pdf.js-extract');
import { PDFDocument } from 'pdf-lib';

import fs from 'fs';

async function cadastraTurma (bufferPdfTurma){
    
    const pdfExtract = new PDFExtract();
    const options = {
        normalizeWhitespace: true,
    }; // Opções padrão

    pdfExtract.extractBuffer(bufferPdfTurma, options, (err, data) =>  {
        if (err) return console.error(err);
        data.pages.forEach(async (page, index) => {
            if (index % 2 === 1) return;

            const textoPagina = page.content.map(item => item.str);
            const nomeAluno = textoPagina[6];
            // A posição 6 representa onde nas coordenadas X e Y do PDF está o nome do aluno.

            console.log('Texto extraído:', nomeAluno);
            const pdfAluno = await PDFDocument.create();
            const pdfTurma = await PDFDocument.load(bufferPdfTurma);

            const [paginaAluno] = await pdfAluno.copyPages(pdfTurma, [index]);
            pdfAluno.addPage(paginaAluno);

            fs.writeFileSync(`app/turmas/AGM1${nomeAluno}.pdf`, await pdfAluno.save());
        });
    });

}

async function atualizarCacheTurmas (turma) {
    if (!fs.existsSync(`app/turmas/${turma}`)){
        const jsonTurmas = fs.readFileSync('app/cacheTurmas.json', 'utf8');
    }
}

// Criar o diretório da turma.
// Criar o cache da turma.

const pdfPath = fs.readFileSync('app/teste.pdf');
cadastraTurma(pdfPath);