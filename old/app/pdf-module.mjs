import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const { PDFExtract }  = require('pdf.js-extract');
import { PDFDocument } from 'pdf-lib';

import fs from 'fs';

export function registerClass (classPdfBuffer){
    
    const pdfExtractor = new PDFExtract();
    const options = {
        normalizeWhitespace: true,
    };

    pdfExtractor.extractBuffer(classPdfBuffer, options, (err, data) =>  {
        if (err) return console.error(err);

        const firstPageText = data.pages[0].content.map(item => item.str);
        let classId = firstPageText[34];
        // Position 34 contains the class ID in the PDF text coordinates.
        classId = classId.replace('SJIT', '');

        try{
            createClassDirectory(classId)
        } catch (error) {
            return error;
        }
        
        data.pages.forEach(async (page, index) => {
            if (index % 2 === 1) return;

            const pageText = page.content.map(item => item.str);
            const studentName = pageText[6];
            // Position 6 contains the student name in the PDF text coordinates.

            // console.log('Extracted text:', studentName);
            const studentPdf = await PDFDocument.create();
            const classPdf = await PDFDocument.load(classPdfBuffer);

            const [studentPage] = await studentPdf.copyPages(classPdf, [index]);
            studentPdf.addPage(studentPage);

            fs.writeFileSync(`app/classes/${classId}/${studentName}.pdf`, await studentPdf.save());
        });
    });

}

export async function updateClassCache () {
    if (!fs.existsSync('app/class-cache.json')){
        fs.writeFileSync('app/class-cache.json', JSON.stringify({}));
    }

    const json = fs.readFileSync('app/class-cache.json', 'utf8');
    const classesJson = JSON.parse(json);

    fs.readdirSync('app/classes').forEach((className) => {
        if (classesJson[className]){
            console.log(`Class ${className} already exists in the cache.`);
            return false;
        }

        classesJson[className] = {"students": []}
        fs.readdirSync(`app/classes/${className}`).forEach((studentName) => {
            classesJson[className].students.push(studentName);
        });
    })
    fs.writeFileSync('app/class-cache.json', JSON.stringify(classesJson, null, 2));
}

async function createClassDirectory (className) {
    if (!fs.existsSync(`app/classes/${className}`)){
        fs.mkdirSync(`app/classes/${className}`, { recursive: true });
        return true;
    }
    return false;
}
