type SummaryListProps = {
  items: Array<{ label: string; value: string }>;
};

export function SummaryList({ items }: SummaryListProps) {
  return (
    <dl className="space-y-4">
      {items.map((item) => (
        <div
          className="flex flex-col gap-1 border-b border-divider pb-4 last:border-b-0 last:pb-0 md:flex-row md:items-start md:justify-between"
          key={`${item.label}-${item.value}`}
        >
          <dt className="text-sm text-text-muted">{item.label}</dt>
          <dd className="max-w-lg text-sm font-medium text-text-primary md:text-right">
            {item.value}
          </dd>
        </div>
      ))}
    </dl>
  );
}
