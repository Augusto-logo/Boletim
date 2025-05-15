import pkg from 'whatsapp-web.js';
const { Client, LocalAuth, MessageMedia } = pkg;
import qrcode from 'qrcode-terminal';

const client = new Client({
    authStrategy: new LocalAuth()
});

export function iniciarAmbientWPP(){
    client.on('ready', () => {
        console.log('Client is ready!');
    });

    client.on('qr', qr => {
        qrcode.generate(qr, {small: true});
    });

    client.initialize();   
};

export async function enviarMensagem (telefone, turma, nomeAluno){
    console.log(telefone, turma, nomeAluno);
    const arquivo = `app/${turma}/${nomeAluno}.pdf`;
    const destino = telefone + '@c.us';
    const media = MessageMedia.fromFilePath(arquivo);
    await client.sendMessage(destino, media);
}


