import { z } from "zod";

export const ApprovalStatus = z.enum([
  "STANDARD",
  "AUTO_APPROVE",
  "MANAGER_REVIEW",
  "FINANCE_REVIEW",
  "INVALID",
]);

export type ApprovalStatus = z.infer<typeof ApprovalStatus>;

export const Invoice = z.object({
  id: z.number().int().positive("ID must be a positive integer"),
  vendor: z
    .string()
    .trim()
    .min(1, "Vendor is required")
    .max(100, "Vendor max length is 100"),
  amount: z
    .number()
    .finite()
    .gt(0, "Amount must be greater than 0")
    .refine(
      (val) => /^\d{1,10}(\.\d{1,2})?$/.test(val.toString()),
      "Amount must have at most 12 total digits and up to 2 decimal places"
    ),
  status: z.string().trim().min(1).max(30).default("PENDING"),
  approval: ApprovalStatus.nullable().optional().default(null),
});

export type Invoice = z.infer<typeof Invoice>;
