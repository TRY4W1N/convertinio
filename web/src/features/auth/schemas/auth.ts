import { z } from "zod";

export const authSchema = z.object({
  email: z.email("Введите корректный email"),
  password: z.string().min(1, "Введите пароль"),
});

export type AuthFormValues = z.infer<typeof authSchema>;
