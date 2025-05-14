
const express = require('express');
const cors = require('cors');
const fs = require('fs');
const path = require('path')

const multer = require('multer');
const upload = multer({ dest: 'uploads/' });

const app = express();
app.use(cors());
app.use(express.json());


app.post('/enviar-dados', (req, res) => {
  console.log('Recebido:', req.body);
  res.json({ status: 'OK', recebido: req.body });
});

app.get('/fetch-turmas', (req, res) => {
  const turmas = JSON.parse(fs.readFileSync('cacheTurmas.json', 'utf8'));
  console.log('Turmas:', turmas);
  res.json(turmas);
});

app.post('/upload', upload.single('boletim'), (req, res) => {
  res.json(req.file);
});

app.listen(3000, () => console.log('Servidor rodando na porta 3000'));
