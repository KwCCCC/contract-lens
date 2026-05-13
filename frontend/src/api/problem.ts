import { z } from "zod";

export const ProblemDetailsSchema = z.object({
  type: z.string(),
  title: z.string(),
  status: z.number(),
  code: z.string(),
  detail: z.string().optional(),
  stage: z.string().optional(),
  item_id: z.string().optional(),
});

export type ProblemDetails = z.infer<typeof ProblemDetailsSchema>;

export class ProblemError extends Error {
  detail: ProblemDetails;

  constructor(detail: ProblemDetails) {
    super(detail.title);
    this.name = "ProblemError";
    this.detail = detail;
  }
}
