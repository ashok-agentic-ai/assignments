const patient1 = {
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

const patient2 = {
    id: 2, 
    age: 55,
    fname: "kiru", 
    email: "kiru@gmail.com",
    address: {
        street:"street 2",
        city: "city 2", 
        zipcode: 500200
    }, 
    phone: 523456789
}

const patient3 = {
    id: 3, 
    age: 65,
    fname: "vivek", 
    email: "vivek@gmail.com",
    address: {
        street:"street 3",
        city: "city 3", 
        zipcode: 700200
    }, 
    phone: 323456789
}

const patientArray = [patient1, patient2, patient3]

console.log (typeof(patient1))

console.log (typeof(patientArray))

console.log (typeof(patientArray[0].phone))
console.log ((patientArray[0].phone))
