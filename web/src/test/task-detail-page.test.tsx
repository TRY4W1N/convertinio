import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";

import { AppProviders } from "@/app/providers/AppProviders";
import { createQueryClient } from "@/app/providers/query-client";
import { useTaskFiles } from "@/features/tasks/hooks/useTaskFiles";
import { useTask } from "@/features/tasks/hooks/useTask";
import { useTaskResults } from "@/features/tasks/hooks/useTaskResults";
import { TaskDetailPage } from "@/pages/TaskDetailPage";
import { APIError } from "@/shared/api/http";

vi.mock("@/features/tasks/hooks/useTask", () => ({
  useTask: vi.fn(),
}));

vi.mock("@/features/tasks/hooks/useTaskFiles", () => ({
  useTaskFiles: vi.fn(),
}));

vi.mock("@/features/tasks/hooks/useTaskResults", () => ({
  useTaskResults: vi.fn(),
}));

function renderTaskDetail() {
  render(
    <AppProviders client={createQueryClient()}>
      <MemoryRouter initialEntries={["/task/task-1"]}>
        <Routes>
          <Route element={<TaskDetailPage />} path="/task/:taskId" />
          <Route element={<div>login screen</div>} path="/login" />
        </Routes>
      </MemoryRouter>
    </AppProviders>,
  );
}

const baseTask = {
  created_at: "2026-04-04T10:00:00Z",
  error: null,
  id: "task-1",
  msg: null,
  params: { font_size: 20 },
  status: "SUCCESS",
  type: "SUBTITLING",
  updated_at: "2026-04-04T10:01:00Z",
  user_id: "user-1",
} as const;

describe("task detail page", () => {
  it("renders files from the backend on direct open", async () => {
    vi.mocked(useTask).mockReturnValue({
      data: baseTask,
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskFiles).mockReturnValue({
      data: {
        items: [
          {
            created_at: "2026-04-04T10:00:00Z",
            filename: "clip.mp4",
            id: "file-1",
            task_id: "task-1",
            typeof: "VIDEO",
            updated_at: "2026-04-04T10:00:00Z",
          },
        ],
      },
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskResults).mockReturnValue({
      data: { items: [] },
      isError: false,
      isPending: false,
    } as never);

    renderTaskDetail();

    expect(await screen.findByText("clip.mp4")).toBeInTheDocument();
    expect(screen.getByText("VIDEO")).toBeInTheDocument();
  });

  it("renders russian copy and moves ids to the technical section", async () => {
    const user = userEvent.setup();

    vi.mocked(useTask).mockReturnValue({
      data: baseTask,
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskFiles).mockReturnValue({
      data: {
        items: [
          {
            created_at: "2026-04-04T10:00:00Z",
            filename: "clip.mp4",
            id: "file-1",
            task_id: "task-1",
            typeof: "VIDEO",
            updated_at: "2026-04-04T10:00:00Z",
          },
        ],
      },
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskResults).mockReturnValue({
      data: {
        items: [
          {
            download_url: "/download/result-1",
            filename: "result.mp4",
            id: "result-1",
          },
        ],
      },
      isError: false,
      isPending: false,
    } as never);

    renderTaskDetail();

    expect(await screen.findByText("Карточка задачи")).toBeInTheDocument();
    expect(
      screen.getByText("Результаты готовы для скачивания."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Файлы, загруженные для этой задачи."),
    ).toBeInTheDocument();
    expect(screen.queryByText("Task detail")).not.toBeInTheDocument();
    expect(screen.queryByText("Task ID")).not.toBeInTheDocument();

    await user.click(screen.getByText("Техническая информация"));

    expect(screen.getByText("ID задачи")).toBeInTheDocument();
    expect(screen.getByText("ID файлов")).toBeInTheDocument();
    expect(screen.getByText("ID результатов")).toBeInTheDocument();
  });

  it("does not render raw backend error and message block", async () => {
    vi.mocked(useTask).mockReturnValue({
      data: {
        ...baseTask,
        error: "worker_exception",
        msg: "ffmpeg failed with code 1",
        status: "ERROR",
      },
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskFiles).mockReturnValue({
      data: { items: [] },
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskResults).mockReturnValue({
      data: { items: [] },
      isError: false,
      isPending: false,
    } as never);

    renderTaskDetail();

    expect(
      await screen.findByText("Во время обработки возникла ошибка."),
    ).toBeInTheDocument();
    expect(screen.queryByText("Сообщения и ошибки")).not.toBeInTheDocument();
    expect(screen.queryByText(/worker_exception/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/ffmpeg failed/i)).not.toBeInTheDocument();
  });

  it("redirects to login when files endpoint returns 401", async () => {
    vi.mocked(useTask).mockReturnValue({
      data: baseTask,
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskFiles).mockReturnValue({
      error: new APIError(401, "unauthorized"),
      isError: true,
      isPending: false,
    } as never);
    vi.mocked(useTaskResults).mockReturnValue({
      data: { items: [] },
      isError: false,
      isPending: false,
    } as never);

    renderTaskDetail();

    expect(await screen.findByText("login screen")).toBeInTheDocument();
  });

  it("shows loading state for files when opened directly", async () => {
    vi.mocked(useTask).mockReturnValue({
      data: baseTask,
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskFiles).mockReturnValue({
      isError: false,
      isPending: true,
    } as never);
    vi.mocked(useTaskResults).mockReturnValue({
      data: { items: [] },
      isError: false,
      isPending: false,
    } as never);

    renderTaskDetail();

    expect(
      await screen.findByText("Загружаем список файлов, привязанных к задаче."),
    ).toBeInTheDocument();
  });

  it("renders result_not_ready state", async () => {
    vi.mocked(useTask).mockReturnValue({
      data: baseTask,
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskFiles).mockReturnValue({
      data: { items: [] },
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskResults).mockReturnValue({
      error: new APIError(409, "result_not_ready"),
      isError: true,
      isPending: false,
    } as never);

    renderTaskDetail();

    expect(
      await screen.findByText(
        "Результат ещё не готов, хотя задача уже в статусе SUCCESS.",
      ),
    ).toBeInTheDocument();
  });

  it("renders result_unavailable state", async () => {
    vi.mocked(useTask).mockReturnValue({
      data: baseTask,
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskFiles).mockReturnValue({
      data: { items: [] },
      isError: false,
      isPending: false,
    } as never);
    vi.mocked(useTaskResults).mockReturnValue({
      error: new APIError(409, "result_unavailable"),
      isError: true,
      isPending: false,
    } as never);

    renderTaskDetail();

    expect(
      await screen.findByText("Результат больше недоступен для скачивания."),
    ).toBeInTheDocument();
  });
});
