import { Invoice } from "./invoice.schema.js";

async function getInvoices(): Promise<Invoice[]> {
  const url = "http://127.0.0.1:8000/invoices";
  const response = await fetch(url);

  if (!response.ok) {
    const errorBody = await response.text().catch(() => "");
    throw new Error(
      `HTTP ${response.status} ${response.statusText}${errorBody ? `: ${errorBody}` : ""}`
    );
  }

  return (await response.json()) as Invoice[];
}

function validateInvoices(invoices: unknown[]): Invoice[] {
  const validInvoices: Invoice[] = [];

  for (const item of invoices) {
    const result = Invoice.safeParse(item);
    if (result.success) {
      validInvoices.push(result.data);
    } else {
      console.error("Invalid invoice:", item);
      for (const issue of result.error.issues) {
        const field = issue.path.join(".") || "root";
        console.error(`  -> ${field}: ${issue.message}`);
      }
    }
  }

  return validInvoices;
}

interface InvoiceSummary {
  totalInvoices: number;
  totalRevenue: number;
  highestValueInvoice: Invoice | null;
  customers: string[];
  invoicesByCustomer: Record<string, Invoice[]>;
}

function getSummary(invoices: Invoice[]): InvoiceSummary {
  let totalRevenue = 0;
  let highestValueInvoice: Invoice | null = null;
  const invoicesByCustomer: Record<string, Invoice[]> = {};

  for (const invoice of invoices) {
    totalRevenue += invoice.amount;

    if (
      highestValueInvoice === null ||
      invoice.amount > highestValueInvoice.amount
    ) {
      highestValueInvoice = invoice;
    }

    const customer = invoice.vendor;
    if (!invoicesByCustomer[customer]) {
      invoicesByCustomer[customer] = [];
    }
    invoicesByCustomer[customer].push(invoice);
  }

  return {
    totalInvoices: invoices.length,
    totalRevenue: Number(totalRevenue.toFixed(2)),
    highestValueInvoice,
    customers: Object.keys(invoicesByCustomer),
    invoicesByCustomer,
  };
}

async function main(): Promise<void> {
  const invoices = await getInvoices();
  const validInvoices = validateInvoices(invoices);
  // console.log(
  //   `\nValid invoices (${validInvoices.length}/${invoices.length}):`,
  //   validInvoices
  // );

  const summary = getSummary(validInvoices);
  console.log("\nInvoice Summary:\n", JSON.stringify(summary, null, 2));
}

main().catch((error: unknown) => {
  if (error instanceof Error) {
    console.error("Failed to fetch invoices:", error.message);
  } else {
    console.error("Failed to fetch invoices:", error);
  }
});
