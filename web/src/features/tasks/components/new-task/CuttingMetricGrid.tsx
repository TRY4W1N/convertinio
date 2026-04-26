type CuttingMetricGridProps = {
  items: Array<{
    label: string;
    value: string;
  }>;
};

export function CuttingMetricGrid({ items }: CuttingMetricGridProps) {
  return (
    <div className="grid gap-4 md:grid-cols-4">
      {items.map((item) => (
        <div
          className="rounded-2xl bg-surface-elevated p-4 text-sm"
          key={item.label}
        >
          <div className="text-text-secondary">{item.label}</div>
          <div className="mt-2 font-medium text-text-primary">{item.value}</div>
        </div>
      ))}
    </div>
  );
}
