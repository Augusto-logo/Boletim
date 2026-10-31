// Read form fields and return them as an object.
export function getFormData() {
    const studentForm = document.getElementById('student-form');
    const formData = new FormData(studentForm);
    const data = Object.fromEntries(formData);
    console.log(data);
    return data;
}

// Submit form data to the server.
export async function submitFormData(studentData) {
    const url = "http://localhost:3000/deliveries";

    try {
        const response = await fetch(url,{
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(studentData)
        });
        if (!response.ok) {
            throw new Error('Request failed: ' + response.status);
        }
        alert('Dados enviados com sucesso!');
    } catch (error) {
        console.error(error.message);
    }
}

// Display the dialog for uploading a report card.
export function showDialog() {
    const dialog = document.getElementById('report-card-dialog');
    dialog.showModal();
    const closeButton = document.getElementById('close-dialog-button');
    closeButton.addEventListener('click', function() {
        dialog.close();
    });
}

// Upload the class report card file to the server.
export async function uploadReportCard() {
    const formData = new FormData();
    formData.append('reportCard', document.getElementById('report-card-input').files[0]);
    console.log(formData.get('reportCard'));
    

    try {
        const response = await fetch('http://localhost:3000/report-cards', {
            method: 'POST',
            body: formData
        });
        console.log(response.status);
    } catch (error) {
        console.error('Failed to upload the file:', error);
    }
    // Example of the former client-side PDF upload flow:
    // const fileInput = document.createElement('input');
    // fileInput.type = 'file';
    // fileInput.id = 'reportCardFile';
    // fileInput.accept = 'application/pdf';

    // const submitButton = document.createElement('button');
    // submitButton.textContent = 'Submit';
    // submitButton.addEventListener('click', async (event) => {
    //     event.preventDefault();

    //     // PDF-lib and PDFjs structures for file handling.
    //     const selectedFile = document.getElementById('reportCardFile').files[0];
    //     const arrayBuffer = await selectedFile.arrayBuffer();
    //     const pdfDocument = await PDFDocument.load(arrayBuffer);
    //     const pageCount = pdfDocument.getPageCount();

    //     const pdfjsLib = window['pdfjs-dist/build/pdf'];
    //     pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/2.9.359/pdf.worker.min.js';

    //     const loadingTask = pdfjsLib.getDocument({ data: arrayBuffer });
    //     const pdf = await loadingTask.promise;

    //     for (let pageIndex = 0; pageIndex < pageCount; pageIndex++) {
    //         const newPdfDocument = await PDFDocument.create();
    //         const [copiedPage] = await newPdfDocument.copyPages(pdfDocument, [pageIndex]);
    //         newPdfDocument.addPage(copiedPage);

    //         const pdfBytes = await newPdfDocument.save();
    //         const blob = new Blob([pdfBytes], { type: 'application/pdf' });

    //         // Extract page text and use it to name the file.
    //         const page = await pdf.getPage(pageIndex + 1);
    //         const textContent = await page.getTextContent();
    //         const textItems = textContent.items;
    //         let fileName = '';
    //         while (textItems[pageIndex].str !== 'ESCOLA') {
    //             console.log(textItems[pageIndex].str);
    //             pageIndex++;
    //         }
    //         const uploadData = new FormData();
    //         uploadData.append('folderName', selectedFile.name);
    //         uploadData.append('file', blob, fileName);

    //         await fetch(API_BASE_URL + '/upload', {
    //             method: 'POST',
    //             body: uploadData,
    //         }).then(() => {
    //             alert('File uploaded successfully');
    //             document.body.removeChild(overlay);
    //         }).catch(error => console.error('Failed to upload the file:', error));
    //     }
    //     event.preventDefault();
    // });

    // const closeButton = document.createElement('button');
    // closeButton.textContent = 'Close';
    // closeButton.addEventListener('click', function() {
    //     document.body.removeChild(overlay);
    // });

};
