import { fetchTurmas, carregarDadosAlunos, carregarTurmas } from "./modules/formularioAluno.js";
import { carregarDadosFormulario, enviarDadosFormulario, enviarBoletim, mostrarPopup } from "./modules/formularioBoletim.js";
let dataTurmas = null;

// Carrega as turmas ao carregar a página.
document.addEventListener('DOMContentLoaded', function() {
    (async() => {
        dataTurmas = await fetchTurmas();
        console
        carregarTurmas(dataTurmas);
    })();
});

// Carrega os alunos baseado na turma selecionada.
document.getElementById('select-turma').addEventListener('change', function() {
    const turmaSelecionada = this.value;
    carregarDadosAlunos(dataTurmas, turmaSelecionada);
});

// Envia os dados do formulário para enviar o arquivo para o WPP
document.getElementById('form-aluno').addEventListener('submit', function(event) {
    event.preventDefault(); 

    const dadosFormulario = carregarDadosFormulario();

    enviarDadosFormulario(dadosFormulario);
});

// Limpa o select de alunos quando o botão de resetar é clicado.
document.getElementById('btn-reset').addEventListener('click', function() {
    const selectAluno = document.getElementById('select-aluno');
    selectAluno.innerHTML = '';
});

// Tela para envio do arquivo de boletim pro servidor
document.getElementById('btn-cadastrar-turma').addEventListener('click', function() {
    mostrarPopup();
    
});
document.getElementById('form-boletim').addEventListener('submit', function(event) {
    event.preventDefault(); 
    
    enviarBoletim();
});