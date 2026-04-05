import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

import { TaskRow } from "@/shared/ui/TaskRow";

describe("task row", () => {
  it("does not show the task uuid in the list row", () => {
    render(
      <MemoryRouter>
        <TaskRow
          task={{
            created_at: "2026-04-04T10:00:00Z",
            error: null,
            id: "task-1",
            msg: null,
            status: "SUCCESS",
            type: "SUBTITLING",
            updated_at: "2026-04-04T10:01:00Z",
          }}
        />
      </MemoryRouter>,
    );

    expect(screen.getByText("Субтитры")).toBeInTheDocument();
    expect(screen.queryByText("task-1")).not.toBeInTheDocument();
  });
});
