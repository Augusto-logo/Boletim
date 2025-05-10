// Pega os dados do formulário e retorna um objeto com os dados.
export function carregarDadosFormulario() {
    const formAluno = document.getElementById('form-aluno');
    const formData = new FormData(formAluno);
    const data = Object.fromEntries(formData);
    console.log('Dados do formulário:', data);
    return data;
}

// Enviar os dados do formulário para o servidor.
export async function enviarDadosFormulario(dadosAluno) {
    const url = "http://localhost:3000/enviar-dados";

    try {
        const response = await fetch(url,{
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(dadosAluno)
        });
        if (!response.ok) {
            throw new Error('Erro na requisição: ' + response.status);
        }
        alert('Dados enviados com sucesso!');
    } catch (error) {
        console.error(error.message);
    }
}
// Enviar o arquivo de Boletim da turma para o servidor.
export function enviarBoletim() {
    //TODO Ver o que tem a ver com o envio do boletim e o que tem a ver com o pop-up
    const overlay = document.createElement('div');
    overlay.className = 'overlay';
    const popup = document.createElement('div');
    popup.className = 'popup';

    // campos do arquivo
    enviarBoletim();
    const file = document.createElement('input');
    file.type = 'file';
    file.id = 'boletimFile';
    file.accept = 'application/pdf';

    const btnEnviar = document.createElement('button');
    btnEnviar.textContent = 'Enviar';
    btnEnviar.addEventListener('click', async (e) => {
        e.preventDefault();

        // Estruturas do PDF-lib e PDFjs para manuseio de arquivos
        const fileInput = document.getElementById('boletimFile');
        const file = fileInput.files[0];
        const arrayBuffer = await file.arrayBuffer();
        const pdfDoc = await PDFDocument.load(arrayBuffer);
        const pdfPages = pdfDoc.getPageCount();

        const pdfjsLib = window['pdfjs-dist/build/pdf'];
        pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/2.9.359/pdf.worker.min.js';

        const loadingTask = pdfjsLib.getDocument({ data: arrayBuffer });
        const pdf = await loadingTask.promise;

        for (let i = 0; i < pdfPages; i++) {
            const newPdfDoc = await PDFDocument.create();
            const [copiedPage] = await newPdfDoc.copyPages(pdfDoc, [i]);
            newPdfDoc.addPage(copiedPage);

            const pdfBytes = await newPdfDoc.save();
            const blob = new Blob([pdfBytes], { type: 'application/pdf' });

            // Extrai o texto da página e usa para nomear o arquivo
            const page = await pdf.getPage(i + 1);
            const textContent = await page.getTextContent();
            const textItems = textContent.items;
            let nomeArquivo = '';
            while (textItems[i].str != 'ESCOLA'){
                console.log(textItems[i].str);
                i++;
            }
            const formData = new FormData();
            formData.append('folderName', file.name);
            formData.append('file', blob, nomeArquivo);

            await fetch(API_BASE_URL + '/upload',{
                method: 'POST',
                body: formData,
            }).then(() => {
                alert('Arquivo enviado com sucesso');
                document.body.removeChild(overlay); 
            }).catch(error => console.error('Erro ao enviar o arquivo:', error));
        }
        e.preventDefault();
    });

    const btnClose = document.createElement('button');
    btnClose.textContent = 'Fechar';
    btnClose.addEventListener('click', function() {
        document.body.removeChild(overlay);
    });

    // appends do HTML
    popup.appendChild(file);
    popup.appendChild(btnEnviar);
    popup.appendChild(btnClose);
    overlay.appendChild(popup);
    document.body.appendChild(overlay);
}