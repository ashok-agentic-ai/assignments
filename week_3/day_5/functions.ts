interface Patient {
    id: number, 
    age: number,
    fname: string, 
    email: string,
    address: Address,
    phone: number
}

interface Address {
        street: string,
        city: string, 
        zipcode: number
}
function getPatient(): Patient {
        return {
            id: 1, 
            age: 75,
            fname: "murali", 
            email: "murali@gmail.com",
            address: {
                street:"street 1",
                city: "city 1", 
                zipcode: 600200
            }, 
            phone: 123456789
        }
}

let patient = getPatient();

console.log(patient.phone)