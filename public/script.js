import { carregarTurmas, carregarAlunos } from "./modules/carregarFormulario";
import { enviarFormulario, enviarBoletim } from "./modules/enviarFormulario";

const API_BASE_URL = "http://localhost:3000"
const { PDFDocument } = PDFLib



// Carrega as turmas ao carregar a página.
document.addEventListener('DOMContentLoaded', function() {
    carregarTurmas();
    // Colocar o evento carregarALunos aqui.
    // CarregarAlunos(turma);
});
// Envia os dados do formulário para enviar o arquivo para o WPP
formAluno.addEventListener('submit', (event) => {
    event.preventDefault();
    enviarFormulario();
});

// Tela para envio do arquivo de boletim pro servidor
document.getElementById('btnBoletim').addEventListener('click', function() {
    enviarBoletim();
});