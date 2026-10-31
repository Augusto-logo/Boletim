import { fetchClasses, loadStudents, loadClasses } from "./modules/student-form.js";
import { getFormData, submitFormData, uploadReportCard, showDialog } from "./modules/report-card-form.js";

let classData = null;

// Load classes when the page is ready.
document.addEventListener('DOMContentLoaded', function() {
    (async() => {
        classData = await fetchClasses();
        loadClasses(classData);
    })();
});

// Load students when the selected class changes.
document.getElementById('class-select').addEventListener('change', function() {
    const selectedClass = this.value;
    loadStudents(classData, selectedClass);
});

// Submit the form data to send a report card through WhatsApp.
document.getElementById('student-form').addEventListener('submit', function(event) {
    event.preventDefault(); 

    const formData = getFormData();

    submitFormData(formData);
});

// Clear the student select when the reset button is clicked.
document.getElementById('reset-button').addEventListener('click', function() {
    const studentSelect = document.getElementById('student-select');
    studentSelect.innerHTML = '';
});

// Open the report card upload dialog.
document.getElementById('register-class-button').addEventListener('click', function() {
    showDialog();
    
});
document.getElementById('report-card-form').addEventListener('submit', function(event) {
    event.preventDefault(); 
    
    uploadReportCard();
});