// Busca as turmas cadastradas no sistema.
export function carregarTurmas() {
    fetch(API_BASE_URL + '/carrega-turmas')
        .then(response => response.json())
        .then(data => {
            const selectTurma = document.getElementById('turma');
            data.forEach(turma => {
                const option = document.createElement('option');
                option.value = turma.value;
                option.textContent = turma.label;
                selectTurma.appendChild(option);
            });
            //#todo remover o evento de carregarAlunos do CarregarTurmas.
            selectTurma.addEventListener('change', function() {
                carregaAlunos(selectTurma.value);
            });
        })
        .catch(error => console.error('Erro ao buscar as turmas:', error));
}


// 1. Busca os nomes e os telefones dos alunos de uma turma já cadastrada.
// 2. Desbloquear o campo para selecionar um aluno.
export function carregarDadosAlunos(turma) {
    fetch(`${API_BASE_URL}/carrega-nomes?turma=${turma}`)
        .then(response => response.json())
        .then(data => {
            const selectNome = document.getElementById('nome');
            selectNome.innerHTML = '';

            data.forEach(nome => {
                const option = document.createElement('option');
                option.value = nome;
                option.textContent = nome;
                selectNome.appendChild(option);
            });
        })
        .catch(error => console.error('Erro ao buscar os nomes dos alunos:', error));
}

// TODO - Carregar o número de telefone baseado no aluno selecionado.
export function carregarTelefoneAluno(){
    
}