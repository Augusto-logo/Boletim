// import { enviarBoletim, IniciarAmbienteWpp } from './wppModule.mjs';
const json = require('jsonfile');
const express = require('express');
let cors = require("cors");
const app = express();
// const port = process.env.PORT || 3000;
const port = 3000;

app.use(cors({
    origin: 'http://localhost:5502'
}));

// Módulos para manipulação dos arquivos e pastas
const fs = require('fs');
const path = require('path');

// **ROTAS
// Rota para enviar os dados das turmas registradas.
app.get('/get-turmas', async (req, res) => {

    turmas = json.readFileSync(path.join(__dirname, 'cacheTurmas.json'));
    res.send(turmas);
});

app.post('/set-turmas', async (req, res) => {
    const turmas = req.body;
});

// Rota para enviar os dados para o número de telefone
app.post('/send-mensagem', async (req, res) => {
    enviarBoletim(req, res);
});

// Starts do servidor
app.listen(port, () => {
    // IniciarAmbienteWpp();
    console.log(`Servidor escutando em http://localhost:${port}`);
});