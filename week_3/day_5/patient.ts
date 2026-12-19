interface MedicalHistory {
type: string;
fromWhen: Date;
familyHistory: boolean;
}

interface Patient {
patientId: number;
name: string;
age: number;
medicalHistory: MedicalHistory;
}

const patients: Patient[] = [];

function addPatient(patient: Patient): Patient[] {
    patients.push(patient);
    return patients;
}

function displayPatient(patient: Patient): void {
    console.log(`Patient ID: ${patient.patientId}`);
    console.log(`Name: ${patient.name}`);
    console.log(`Age: ${patient.age}`);
    console.log("Medical History:");
    console.log(`  Type: ${patient.medicalHistory.type}`);
    console.log(`  From When: ${patient.medicalHistory.fromWhen.toDateString()}`);
    console.log(`  Family History: ${patient.medicalHistory.familyHistory ? "Yes" : "No"}`);
}

function displayPatients(){
    for (let patient of patients){
        if (patient.age > 60) {
            console.log(` ${patient.name} is a senior citizen`)
        }
        let category = getCategory(patient);
        console.log(`${patient.name} Enrolled for ${category}`)
        displayPatient(patient);
        console.log("----------------------------")
    }
}

function getCategory(patient: Patient): string {
    switch (patient.medicalHistory.type.trim().toLowerCase()) {
        case "diabetes":
            return "Endocrinology (Diabetes Care)";
        case "hypertension":
            return "Cardiology (Hypertension Care)";
        case "none":
            return "General Wellness";
        default:
            return "General Medicine";
    }
}

addPatient({
    patientId: 101,
    name: "Murali",
    age: 68,
    medicalHistory: {
        type: "Diabetes",
        fromWhen: new Date("2018-05-12"),
        familyHistory: true,
    },
});

addPatient({
    patientId: 102,
    name: "Ananya",
    age: 42,
    medicalHistory: {
        type: "Hypertension",
        fromWhen: new Date("2021-09-20"),
        familyHistory: true,
    },
});

addPatient({
    patientId: 103,
    name: "Karthik",
    age: 29,
    medicalHistory: {
        type: "None",
        fromWhen: new Date("2024-01-15"),
        familyHistory: false,
    },
});

addPatient({
    patientId: 104,
    name: "Lakshmi",
    age: 72,
    medicalHistory: {
        type: "Hypertension",
        fromWhen: new Date("2015-11-03"),
        familyHistory: false,
    },
});

addPatient({
    patientId: 105,
    name: "Rahul",
    age: 35,
    medicalHistory: {
        type: "Asthma",
        fromWhen: new Date("2019-07-08"),
        familyHistory: true,
    },
});

displayPatients();
