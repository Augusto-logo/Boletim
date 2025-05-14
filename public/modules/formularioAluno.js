// Busca as turmas cadastradas no sistema.
export async function fetchTurmas() {
    const url = 'http://localhost:3000/fetch-turmas';

    try {
        const response = await fetch(url);
        const jsonData = await response.json();

        return jsonData; 
    } catch (error) {
        console.error('Erro ao resgatar as turmas salvas no sistema:', error);
        return null;
    }
}

// Carrega as turmas no <select-turmas> do HTML.
export async function carregarTurmas(jsonTurmas){
    try {
        const selectTurma = document.getElementById('select-turma');
    
        jsonTurmas.turmas.forEach(turma => {
            const option = document.createElement('option');
            option.textContent = turma.nomeTurma;
            option.value = turma.nomeTurma;
            selectTurma.appendChild(option);
        });
    } catch (error) {
        console.error('Erro ao carregar as turmas da <.select-turma</>:', error);
    }
}

// carrega os alunos baseado na turma selecionada.
export function carregarDadosAlunos(jsonTurmas, turmaSelecionada) {
    const selectAluno = document.getElementById('select-aluno');
    selectAluno.innerHTML = '';

    if (!turmaSelecionada) {
        selectAluno.setAttribute('disabled', 'true');
        selectAluno.innerHTML = '<option value="">Selecione uma turma</option>';
        return;
    }
    selectAluno.removeAttribute('disabled');
    
    const listaAlunos = jsonTurmas.turmas.find(turma => turma.nomeTurma === turmaSelecionada).listaAlunos;

    listaAlunos.forEach(aluno => {
        const option = document.createElement('option');
        option.textContent = aluno;
        option.value = aluno;
        selectAluno.appendChild(option);
    });
}

// TODO - Carregar o número de telefone baseado no aluno selecionado.
export function carregarTelefoneAluno(){
    
}