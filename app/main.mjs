import { enviarMensagem, iniciarAmbientWPP } from './wppModule.mjs';
import json from 'fs';
import express from 'express';
import cors from "cors";

const app = express();
const port = 3000;
app.use(express.json());
app.use(cors({
    origin: "*"
}));

// **ROTAS
// Rota para enviar os dados das turmas registradas.
app.get('/fetch-turmas', async (req, res) => {
    const turmas = json.readFileSync('app/cacheTurmas.json', 'utf8');
    // const turmas = "teste";
    res.send(turmas);
});

app.post('/set-turmas', async (req, res) => {
    const turmas = req.body;
});

// Rota para enviar os dados para o número de telefone
app.post('/enviar-dados', (req, res) => {
    const { telefone, turma, aluno } = req.body;
    enviarMensagem(telefone, turma, aluno)
});

// Starts do servidor
app.listen(port, () => {
    iniciarAmbientWPP();
    console.log(`Servidor escutando em http://localhost:${port}`);
});