type StepperProps = {
  currentStep: number;
  steps: string[];
};

export function Stepper({ currentStep, steps }: StepperProps) {
  return (
    <ol className="grid gap-3 md:grid-cols-4">
      {steps.map((step, index) => {
        const isCurrent = index === currentStep;
        const isDone = index < currentStep;

        return (
          <li
            className="rounded-3xl border border-border bg-surface-elevated p-4"
            key={step}
          >
            <div className="flex items-center gap-3">
              <div
                className={[
                  "grid h-8 w-8 place-items-center rounded-full text-sm font-semibold",
                  isDone || isCurrent
                    ? "bg-accent text-white"
                    : "bg-surface text-text-muted",
                ].join(" ")}
              >
                {index + 1}
              </div>
              <div>
                <div className="text-sm font-medium text-text-primary">
                  {step}
                </div>
                <div className="text-xs text-text-muted">
                  {isDone ? "Готово" : isCurrent ? "Текущий шаг" : "Ожидает"}
                </div>
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
