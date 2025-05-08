// Modulos relacionados ao whatsapp-web.js
const { Client, LocalAuth } = require('whatsapp-web.js');
const { MessageMedia } = require('whatsapp-web.js');
const client = new Client({
    authStrategy: new LocalAuth()
});

const qrcode = require('qrcode-terminal');

export function IniciarAmbienteWpp(){

}

export function enviarBoletim(){
    const data = req.body;
    console.log('Dados recebidos:', data);

    const ano = new Date().getFullYear();
    const trimestre = Math.floor((new Date().getMonth() + 3) / 3).toString();

    const arquivo = path.join(__dirname, 'uploads', ano, trimestre + 'º trimestre', data.turma, data.nome + '.pdf');

    if (fs.existsSync(arquivo)) {
        // Monta a estrutura do número de telefone.
        // cria um objeto de media para enviar o arquivo.
        // chama a função de envio de mensagem.
        const telefone = '55' + data.telefone + '@c.us';
        const media = MessageMedia.fromFilePath(arquivo);
        client.sendMessage(telefone, media);
        res.status(200).send('Arquivo enviado com sucesso');
    } else {
        console.log('Nenhum arquivo recebido');
        res.status(400).send('Nenhum arquivo recebido');
    }
}
