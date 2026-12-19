interface Post {
    userId:string,
    id:number,
    title:string,
    body: string
}

async function getPost() {
    let url = 'https://jsonplaceholder.typicode.com/posts/1'
    const response = await fetch(url);
    const data: Post = await response.json();
    console.log(data)
}

// getPost(); 

interface Invoice {
    id: number,
    vendor: string,
    amount: number,
    status: string,
    approval: string
  }

async function getInvoices() {
    let url = 'http://127.0.0.1:8000/invoices'
    const response = await fetch(url);
    const data: Invoice = await response.json();
    console.log(data)
}

getInvoices();