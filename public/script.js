import { fetchTurmas, carregarDadosAlunos, carregarTurmas } from "./modules/formularioAluno.js";
import { carregarDadosFormulario, enviarDadosFormulario, enviarBoletim } from "./modules/formularioBoletim.js";
let dataTurmas = null;

// Carrega as turmas ao carregar a página.
document.addEventListener('DOMContentLoaded', function() {
    (async() => {
        dataTurmas = await fetchTurmas();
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
    event.preventDefault(); // Previne o envio padrão do formulário
    const dadosFormulario = carregarDadosFormulario();
    console.log('Dados do formulário:', dadosFormulario);
   enviarDadosFormulario(dadosFormulario);
});


// Tela para envio do arquivo de boletim pro servidor
document.getElementById('btn-cadastrar-turma').addEventListener('click', function() {
    // enviarBoletim();
});