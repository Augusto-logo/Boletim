import { enviarMensagem, iniciarAmbientWPP } from './wppModule.mjs';
import { cadastrarTurma, atualizarCacheTurmas } from './pdfModule.mjs';
import json from 'fs';
import express from 'express';
import cors from "cors";
import fs from 'fs';

import multer from 'multer';
const upload = multer({ 
    dest: 'app/buffer/',
 });


const app = express();
const port = 3000;
app.use(express.json());
app.use(cors({
    origin: "*"
}));

// **ROTAS
// Rota para enviar os dados das turmas registradas.
app.get('/get-turmas', async (req, res) => {
    const turmas = json.readFileSync('app/cacheTurmas.json', 'utf8');
    // const turmas = "teste";
    res.send(turmas);
});

app.post('/set-turmas', upload.single('boletim'), (req, res) => {
    const bufferPdfTurma = fs.readFileSync(req.file.path);
    console.log(req.file);
    cadastrarTurma(bufferPdfTurma);
    atualizarCacheTurmas();

    fs.unlink(req.file.path, (err) => {
        if (err) {
            console.error(err);
            return;
        }
        console.log('Arquivo temporário removido com sucesso.');
    });
    res.send('Arquivo recebido e processado com sucesso!');
    
});

// Rota para enviar os dados para o número de telefone
app.post('/send-message', (req, res) => {
    const { turma, nome, telefone } = req.body;
    enviarMensagem(telefone, turma, nome)
});

// Starts do servidor
app.listen(port, () => {
    // iniciarAmbientWPP();
    console.log(`Servidor escutando em http://localhost:${port}`);
});

