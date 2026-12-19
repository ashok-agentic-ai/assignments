export {};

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



