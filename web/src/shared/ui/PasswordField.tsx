import { useState } from "react";

import { Button } from "@/shared/ui/Button";
import { Input } from "@/shared/ui/Input";

type PasswordFieldProps = Omit<React.ComponentProps<typeof Input>, "type">;

export function PasswordField(props: PasswordFieldProps) {
  const [visible, setVisible] = useState(false);

  return (
    <div className="relative">
      <Input {...props} type={visible ? "text" : "password"} />
      <Button
        className="absolute right-1 top-1"
        onClick={() => setVisible((current) => !current)}
        size="sm"
        type="button"
        variant="ghost"
      >
        {visible ? "Скрыть" : "Показать"}
      </Button>
    </div>
  );
}
