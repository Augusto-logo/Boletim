import { sendMessage, initializeWhatsApp } from './whatsapp-module.mjs';
import { registerClass, updateClassCache } from './pdf-module.mjs';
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
    origin: "http://localhost:5502"
}));

// **ROUTES
// Route for retrieving registered classes.
app.get('/classes', async (req, res) => {
    try {
        const classes = json.readFileSync('app/class-cache.json', 'utf8');
        res.send(classes);
    } catch (error) {
        res.status(500).send('Failed to read the class cache.');
        return;
    }
    // const classes = "teste";
    
});

app.post('/report-cards', upload.single('reportCard'), (req, res) => {
    const classPdfBuffer = fs.readFileSync(req.file.path);
    console.log(req.file);
    registerClass(classPdfBuffer);
    updateClassCache();


    fs.unlink(req.file.path, (err) => {
        if (err) {
            console.error(err);
            return;
        }
        console.log('Temporary file removed successfully.');
    });
    res.send('File received and processed successfully!');
    
});

// Route for sending a report card to a phone number.
app.post('/deliveries', (req, res) => {
    const { phoneNumber, className, studentName } = req.body;
    sendMessage(phoneNumber, className, studentName);
});

// Server startup
app.listen(port, () => {
    // initializeWhatsApp();
    console.log(`Server listening at http://localhost:${port}`);
});

