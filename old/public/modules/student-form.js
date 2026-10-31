// Retrieve classes registered in the system.
export async function fetchClasses() {
    const url = 'http://localhost:3000/classes';

    try {
        const response = await fetch(url);
        const jsonData = await response.json();

        return jsonData; 
    } catch (error) {
        console.error('Failed to retrieve saved classes:', error);
        return null;
    }
}

// Populate the class select element.
export async function loadClasses(classData){
    try {
        const classSelect = document.getElementById('class-select');
    
        Object.keys(classData).forEach(className => {
            const option = document.createElement('option');
            option.textContent = className;
            option.value = className;
            classSelect.appendChild(option);
        });
    } catch (error) {
        console.error('Failed to populate the class select:', error);
    }
}

// Load students for the selected class.
export function loadStudents(classData, selectedClass) {
    const studentSelect = document.getElementById('student-select');
    studentSelect.innerHTML = '';

    if (!selectedClass) {
        studentSelect.setAttribute('disabled', 'true');
        studentSelect.innerHTML = '<option value="">Selecione uma turma</option>';
        return;
    }
    studentSelect.removeAttribute('disabled');
    
    const students = classData[selectedClass].students;

    students.forEach(studentName => {
        const option = document.createElement('option');
        option.textContent = studentName;
        option.value = studentName;
        studentSelect.appendChild(option);
    });
}

// TODO: Load the phone number for the selected student.
export function loadStudentPhone(){
    
}