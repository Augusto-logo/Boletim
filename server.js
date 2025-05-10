// server.js
const express = require('express');
const cors = require('cors');

const app = express();
app.use(cors());
const multer = require('multer');
app.use(express.json());

app.post('/enviar-dados', (req, res) => {
  console.log('Recebido:', req.body);
  res.json({ status: 'OK', recebido: req.body });
});

app.get('/teste', (req, res) => {
  res.json({ message: 'Rota de teste funcionando!' });
});

app.listen(3000, () => console.log('Servidor rodando na porta 3000'));
