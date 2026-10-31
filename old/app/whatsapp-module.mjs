import pkg from 'whatsapp-web.js';
const { Client, LocalAuth, MessageMedia } = pkg;
import qrcode from 'qrcode-terminal';

const client = new Client({
    authStrategy: new LocalAuth()
});

export function initializeWhatsApp(){
    client.on('ready', () => {
        console.log('Client is ready!');
    });

    client.on('qr', qr => {
        qrcode.generate(qr, {small: true});
    });

    client.initialize();   
};

export async function sendMessage (phoneNumber, className, studentName){
    console.log(phoneNumber, className, studentName);
    const filePath = `app/classes/${className}/${studentName}.pdf`;
    const recipient = phoneNumber + '@c.us';
    const media = MessageMedia.fromFilePath(filePath);
    await client.sendMessage(recipient, media);
}


