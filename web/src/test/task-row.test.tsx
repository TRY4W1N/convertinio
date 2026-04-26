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

  it("does not show raw backend error and message text", () => {
    render(
      <MemoryRouter>
        <TaskRow
          task={{
            created_at: "2026-04-04T10:00:00Z",
            error: "worker_exception",
            id: "task-1",
            msg: "ffmpeg failed with code 1",
            status: "ERROR",
            type: "SUBTITLING",
            updated_at: "2026-04-04T10:01:00Z",
          }}
        />
      </MemoryRouter>,
    );

    expect(screen.getByText("Субтитры")).toBeInTheDocument();
    expect(screen.queryByText(/worker_exception/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/ffmpeg failed/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Ошибка:/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Сообщение:/i)).not.toBeInTheDocument();
  });

  it("shows rejected tasks as cancelled", () => {
    render(
      <MemoryRouter>
        <TaskRow
          task={{
            created_at: "2026-04-04T10:00:00Z",
            error: null,
            id: "task-1",
            msg: null,
            status: "REJECT",
            type: "SUBTITLING",
            updated_at: "2026-04-04T10:01:00Z",
          }}
        />
      </MemoryRouter>,
    );

    expect(screen.getByText("Отменена")).toBeInTheDocument();
    expect(screen.queryByText("Черновик")).not.toBeInTheDocument();
    expect(screen.queryByText("Отклонена")).not.toBeInTheDocument();
  });
});
