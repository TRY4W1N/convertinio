import { Button } from "@/shared/ui/Button";

type UserMenuProps = {
  email: string;
  onLogout: () => void;
  isPending?: boolean;
};

export function UserMenu({
  email,
  isPending = false,
  onLogout,
}: UserMenuProps) {
  return (
    <div className="flex items-center gap-3">
      <div className="hidden text-right md:block">
        <div className="max-w-48 truncate text-sm font-medium text-text-primary">
          {email}
        </div>
      </div>
      <Button onClick={onLogout} size="sm" variant="ghost">
        {isPending ? "Выходим..." : "Выйти"}
      </Button>
    </div>
  );
}
