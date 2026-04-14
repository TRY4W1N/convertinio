import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";

import { AppProviders } from "@/app/providers/AppProviders";
import { createQueryClient } from "@/app/providers/query-client";
import {
  createTask,
  getTaskFileAnalysis,
  markTaskReady,
  startTaskFileAnalysis,
  updateTaskParams,
  uploadTaskFile,
} from "@/features/tasks/api/tasks";
import { NewTaskPage } from "@/pages/NewTaskPage";

vi.mock("@/features/tasks/api/tasks", () => ({
  createTask: vi.fn(),
  getTaskFileAnalysis: vi.fn(),
  getTask: vi.fn(),
  getTaskFiles: vi.fn(),
  getTaskList: vi.fn(),
  getTaskResults: vi.fn(),
  markTaskReady: vi.fn(),
  startTaskFileAnalysis: vi.fn(),
  updateTaskParams: vi.fn(),
  uploadTaskFile: vi.fn(),
}));

function renderNewTaskPage() {
  render(
    <AppProviders client={createQueryClient()}>
      <MemoryRouter initialEntries={["/new"]}>
        <Routes>
          <Route element={<NewTaskPage />} path="/new" />
          <Route element={<div>task detail</div>} path="/task/:taskId" />
        </Routes>
      </MemoryRouter>
    </AppProviders>,
  );
}

describe("new task page", () => {
  it("shows updated russian copy for task type selection", () => {
    renderNewTaskPage();

    expect(screen.getByText("Пошаговое создание")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Выберите режим обработки. Недоступные сценарии помечены как «Скоро».",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Вырезать нужный фрагмент видео после анализа длительности.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Сконвертировать видео в другой формат."),
    ).toBeInTheDocument();
    expect(screen.queryByText("Черновик backend")).not.toBeInTheDocument();
  });

  it("does not show draft fields in the review step", async () => {
    const user = userEvent.setup();

    vi.mocked(createTask).mockResolvedValue({
      id: "task-1",
    } as never);
    vi.mocked(uploadTaskFile).mockResolvedValue({
      created_at: "2026-04-04T10:00:00Z",
      filename: "clip.mp4",
      id: "file-1",
      status: "uploaded",
      task_id: "task-1",
      typeof: "VIDEO",
      updated_at: "2026-04-04T10:00:00Z",
    } as never);
    vi.mocked(markTaskReady).mockResolvedValue({} as never);
    vi.mocked(startTaskFileAnalysis).mockResolvedValue({} as never);
    vi.mocked(getTaskFileAnalysis).mockResolvedValue({} as never);
    vi.mocked(updateTaskParams).mockResolvedValue({} as never);

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: /Конвертация/i }));
    await user.click(screen.getByRole("button", { name: "Далее" }));
    await user.click(screen.getByRole("button", { name: "Далее" }));

    await waitFor(() => {
      expect(createTask).toHaveBeenCalled();
    });
    expect(
      await screen.findByText("Загрузить по одному файлу к задаче."),
    ).toBeInTheDocument();

    const fileInput = screen.getByLabelText(/Видео/i);
    await user.upload(
      fileInput,
      new File(["video"], "clip.mp4", { type: "video/mp4" }),
    );

    await screen.findByText("Загружен");

    await user.click(screen.getByRole("button", { name: "Далее" }));

    expect(
      await screen.findByText("Шаг 4. Проверка и отправка"),
    ).toBeInTheDocument();
    expect(screen.queryByText("Черновик")).not.toBeInTheDocument();
  });
});
