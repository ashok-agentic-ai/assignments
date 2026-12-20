import { z } from "zod";

export const AddressSchema = z.object({
  street: z.string().trim().min(1, "Street cannot be empty"),
  city: z.string().trim().min(1, "City cannot be empty"),
  zipcode: z.number().int().positive("Zipcode must be a positive integer"),
});

export const PatientSchema = z.object({
  id: z.number().int().positive("Patient ID must be a positive integer"),
  age: z
    .number()
    .int()
    .min(0, "Age cannot be negative")
    .max(150, "Age must be 150 or less"),
  fname: z.string().trim().min(1, "First name cannot be empty"),
  email: z.string().trim().email("Invalid email address"),
  address: AddressSchema,
  phone: z.number().int().positive("Phone number must be a positive integer"),
});

export type Address = z.infer<typeof AddressSchema>;
export type Patient = z.infer<typeof PatientSchema>;
