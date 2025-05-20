import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { PDFExtract }  = require('pdf.js-extract');
import { PDFDocument } from 'pdf-lib';

import fs from 'fs';

export function cadastrarTurma (bufferPdfTurma){
    
    const pdfExtract = new PDFExtract();
    const options = {
        normalizeWhitespace: true,
    };

    pdfExtract.extractBuffer(bufferPdfTurma, options, (err, data) =>  {
        if (err) return console.error(err);

        const textoPrimeiraPagina = data.pages[0].content.map(item => item.str);
        let idTurma = textoPrimeiraPagina[34];
        // A posição 34 representa onde nas coordenadas X e Y do PDF está o ID da turma.
        idTurma = idTurma.replace('SJIT', '');

        try{
            criarDiretorioTurma(idTurma)
        } catch (error) {
            return error;
        }
        
        data.pages.forEach(async (page, index) => {
            if (index % 2 === 1) return;

            const textoPagina = page.content.map(item => item.str);
            const nomeAluno = textoPagina[6];
            // A posição 6 representa onde nas coordenadas X e Y do PDF está o nome do aluno.

            // console.log('Texto extraído:', nomeAluno);
            const pdfAluno = await PDFDocument.create();
            const pdfTurma = await PDFDocument.load(bufferPdfTurma);

            const [paginaAluno] = await pdfAluno.copyPages(pdfTurma, [index]);
            pdfAluno.addPage(paginaAluno);

            fs.writeFileSync(`app/turmas/${idTurma}/${nomeAluno}.pdf`, await pdfAluno.save());
        });
    });

}

export async function atualizarCacheTurmas () {
    if (!fs.existsSync('app/cacheTurmas.json')){
        fs.writeFileSync('app/cacheTurmas.json', JSON.stringify({}));
    }

    const json = fs.readFileSync('app/cacheTurmas.json', 'utf8');
    const turmasJson = JSON.parse(json);

    fs.readdirSync('app/turmas').forEach((turma) => {
        if (turmasJson[turma]){
            console.log(`A turma ${turma} já existe no cache.`);
            return false;
        }

        turmasJson[turma] = {"alunos": []}
        fs.readdirSync(`app/turmas/${turma}`).forEach((aluno) => {
            turmasJson[turma].alunos.push(aluno);
        });
    })
    fs.writeFileSync('app/cacheTurmas.json', JSON.stringify(turmasJson, null, 2));
}

async function criarDiretorioTurma (turma) {
    if (!fs.existsSync(`app/turmas/${turma}`)){
        fs.mkdirSync(`app/turmas/${turma}`, { recursive: true });
        return true;
    }
    return false;
}