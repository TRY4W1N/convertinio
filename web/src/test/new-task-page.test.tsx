import { fireEvent, render, screen, waitFor } from "@testing-library/react";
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

function mockSuccessfulDraftUpload() {
  vi.mocked(createTask).mockResolvedValue({
    id: "task-1",
  } as never);
  vi.mocked(uploadTaskFile).mockImplementation((taskId, fileType, file) =>
    Promise.resolve({
      created_at: "2026-04-04T10:00:00Z",
      filename: file.name,
      id: `${fileType.toLowerCase()}-file-1`,
      status: "uploaded",
      task_id: taskId,
      typeof: fileType,
      updated_at: "2026-04-04T10:00:00Z",
    } as never),
  );
  vi.mocked(markTaskReady).mockResolvedValue({} as never);
  vi.mocked(startTaskFileAnalysis).mockResolvedValue({} as never);
  vi.mocked(getTaskFileAnalysis).mockResolvedValue({} as never);
  vi.mocked(updateTaskParams).mockResolvedValue({} as never);
}

describe("new task page", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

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
    expect(screen.queryByText("Текущее состояние")).not.toBeInTheDocument();
  });

  it("does not show draft fields in the review step", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();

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
    expect(screen.getByText("✓ Готово")).toBeInTheDocument();
    expect(fileInput).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Далее" }));

    expect(
      await screen.findByText("Шаг 4. Проверка и отправка"),
    ).toBeInTheDocument();
    expect(screen.queryByText("Черновик")).not.toBeInTheDocument();
  });

  it("creates conversion tasks with the selected target format", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: /Конвертация/i }));
    await user.click(screen.getByRole("button", { name: "Далее" }));
    await user.selectOptions(
      screen.getByLabelText("Формат результата"),
      "webm",
    );
    await user.click(screen.getByRole("button", { name: "Далее" }));

    await waitFor(() => {
      expect(vi.mocked(createTask).mock.calls[0]?.[0]).toEqual({
        params: {
          to_format: "webm",
        },
        type: "CONVERTATION",
      });
    });

    const fileInput = await screen.findByLabelText(/Видео/i);
    await user.upload(
      fileInput,
      new File(["video"], "clip.mp4", { type: "video/mp4" }),
    );

    await screen.findByText("Загружен");

    await user.click(screen.getByRole("button", { name: "Далее" }));

    expect(
      await screen.findByText("Шаг 4. Проверка и отправка"),
    ).toBeInTheDocument();
    expect(screen.getByText("WEBM")).toBeInTheDocument();
  });

  it("uploads files dropped onto an upload block", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: /Конвертация/i }));
    await user.click(screen.getByRole("button", { name: "Далее" }));
    await user.click(screen.getByRole("button", { name: "Далее" }));

    const dropzone = screen.getByText("Видео").closest("label");
    expect(dropzone).not.toBeNull();
    fireEvent.drop(dropzone as HTMLLabelElement, {
      dataTransfer: {
        files: [new File(["video"], "clip.mp4", { type: "video/mp4" })],
      },
    });

    await screen.findByText("Загружен");

    expect(uploadTaskFile).toHaveBeenCalledWith(
      "task-1",
      "VIDEO",
      expect.objectContaining({
        name: "clip.mp4",
      }),
    );
  });

  it("uploads files when browser randomUUID is unavailable", async () => {
    const user = userEvent.setup();
    const originalCrypto = globalThis.crypto;

    vi.stubGlobal("crypto", {});
    mockSuccessfulDraftUpload();

    try {
      renderNewTaskPage();

      await user.click(screen.getByRole("button", { name: /Конвертация/i }));
      await user.click(screen.getByRole("button", { name: "Далее" }));
      await user.click(screen.getByRole("button", { name: "Далее" }));

      const fileInput = await screen.findByLabelText(/Видео/i);
      await user.upload(
        fileInput,
        new File(["video"], "clip.mp4", { type: "video/mp4" }),
      );

      await screen.findByText("Загружен");

      expect(uploadTaskFile).toHaveBeenCalledWith(
        "task-1",
        "VIDEO",
        expect.objectContaining({
          name: "clip.mp4",
        }),
      );
    } finally {
      vi.stubGlobal("crypto", originalCrypto);
    }
  });

  it("allows changing task type after returning to the first step", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: "Далее" }));
    await user.click(screen.getByRole("button", { name: "Далее" }));

    await waitFor(() => {
      expect(vi.mocked(createTask).mock.calls[0]?.[0]).toEqual({
        params: {
          font_size: 20,
        },
        type: "SUBTITLING",
      });
    });

    await user.click(screen.getByRole("button", { name: "Назад" }));
    await user.click(screen.getByRole("button", { name: "Назад" }));
    await user.click(screen.getByRole("button", { name: /Сжатие/i }));
    await user.click(screen.getByRole("button", { name: "Далее" }));
    await user.selectOptions(screen.getByLabelText("Профиль сжатия"), "STRONG");
    await user.click(screen.getByRole("button", { name: "Далее" }));

    await waitFor(() => {
      expect(vi.mocked(createTask).mock.calls[1]?.[0]).toEqual({
        params: {
          level: "STRONG",
        },
        type: "COMPRESSION",
      });
    });
  });

  it("creates compression tasks with the selected compression level", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: /Сжатие/i }));
    await user.click(screen.getByRole("button", { name: "Далее" }));
    await user.selectOptions(screen.getByLabelText("Профиль сжатия"), "STRONG");
    await user.click(screen.getByRole("button", { name: "Далее" }));

    await waitFor(() => {
      expect(vi.mocked(createTask).mock.calls[0]?.[0]).toEqual({
        params: {
          level: "STRONG",
        },
        type: "COMPRESSION",
      });
    });

    const fileInput = await screen.findByLabelText(/Видео/i);
    await user.upload(
      fileInput,
      new File(["video"], "clip.mp4", { type: "video/mp4" }),
    );

    await screen.findByText("Загружен");

    await user.click(screen.getByRole("button", { name: "Далее" }));

    expect(
      await screen.findByText("Шаг 4. Проверка и отправка"),
    ).toBeInTheDocument();
    expect(screen.getByText("STRONG")).toBeInTheDocument();
  });

  it("creates subtitling tasks with the selected font size", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: "Далее" }));
    await user.clear(screen.getByLabelText("Размер шрифта"));
    await user.type(screen.getByLabelText("Размер шрифта"), "32");
    await user.click(screen.getByRole("button", { name: "Далее" }));

    await waitFor(() => {
      expect(vi.mocked(createTask).mock.calls[0]?.[0]).toEqual({
        params: {
          font_size: 32,
        },
        type: "SUBTITLING",
      });
    });

    const videoInput = screen
      .getByText("Видео")
      .closest("label")
      ?.querySelector("input");
    expect(videoInput).not.toBeNull();
    await user.upload(
      videoInput as HTMLInputElement,
      new File(["video"], "clip.mp4", { type: "video/mp4" }),
    );

    const subtitleInput = screen
      .getAllByText("Субтитры")
      .find((element) => element.closest("label"))
      ?.closest("label")
      ?.querySelector("input");
    expect(subtitleInput).not.toBeNull();
    expect(subtitleInput).toHaveAttribute("accept", ".srt");
    await user.upload(
      subtitleInput as HTMLInputElement,
      new File(["subs"], "captions.srt", { type: "application/x-subrip" }),
    );

    await screen.findAllByText("Загружен");
    expect(await screen.findAllByText("✓ Готово")).toHaveLength(2);
    expect(videoInput).toBeDisabled();
    expect(subtitleInput).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Далее" }));

    expect(
      await screen.findByText("Шаг 4. Проверка и отправка"),
    ).toBeInTheDocument();
    expect(screen.getByText("32px")).toBeInTheDocument();
  });

  it("does not mark the joining upload block as complete after adding files", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: /Склейка/i }));
    await user.click(screen.getByRole("button", { name: "Далее" }));
    await user.click(screen.getByRole("button", { name: "Далее" }));

    const fileInput = await screen.findByLabelText(/Видео для склейки/i);
    await user.upload(
      fileInput,
      new File(["video"], "clip.mp4", { type: "video/mp4" }),
    );

    await screen.findByText("Загружен");

    expect(screen.queryByText("✓ Готово")).not.toBeInTheDocument();
    expect(fileInput).not.toBeDisabled();
  });

  it("rejects non-srt subtitle files before upload", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: "Далее" }));
    await user.click(screen.getByRole("button", { name: "Далее" }));

    const subtitleInput = screen
      .getAllByText("Субтитры")
      .find((element) => element.closest("label"))
      ?.closest("label")
      ?.querySelector("input");
    expect(subtitleInput).not.toBeNull();

    fireEvent.change(subtitleInput as HTMLInputElement, {
      target: {
        files: [new File(["subs"], "captions.txt", { type: "text/plain" })],
      },
    });

    expect(
      await screen.findByText(
        "Загрузка не удалась. Выберите файл субтитров в формате .srt.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Ошибка")).toBeInTheDocument();
    expect(screen.getByText("Заменить файл")).toBeInTheDocument();
    expect(uploadTaskFile).not.toHaveBeenCalled();
  });

  it("lets users configure video cutting with readable time controls", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();
    vi.mocked(startTaskFileAnalysis).mockResolvedValue({
      file_id: "video-file-1",
    } as never);
    vi.mocked(getTaskFileAnalysis).mockResolvedValue({
      msg: null,
      result: {
        duration_seconds: 65,
        video_stream: null,
      },
      status: "SUCCESS",
    } as never);

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: /Нарезка видео/i }));
    await user.click(screen.getByRole("button", { name: "Далее" }));

    const fileInput = await screen.findByLabelText(/Видео/i);
    await user.upload(
      fileInput,
      new File(["video"], "clip.mp4", { type: "video/mp4" }),
    );

    expect(
      await screen.findByText(/Длительность видео: 01:05/),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Далее" }));

    expect(await screen.findByText("Шаг 3. Диапазон")).toBeInTheDocument();
    expect(screen.getAllByText("01:05").length).toBeGreaterThan(0);

    const startInput = screen.getByLabelText("Начало");
    const endInput = screen.getByLabelText("Конец");
    await user.clear(startInput);
    await user.type(startInput, "00:10");
    await user.clear(endInput);
    await user.type(endInput, "00:10.1");

    await user.click(screen.getByRole("button", { name: "Далее" }));

    await waitFor(() => {
      expect(updateTaskParams).toHaveBeenCalledWith("task-1", {
        end_seconds: 10.1,
        start_seconds: 10,
      });
    });

    expect(
      await screen.findByText("Шаг 4. Проверка и отправка"),
    ).toBeInTheDocument();
    expect(screen.getByText("10 с - 10.1 с")).toBeInTheDocument();
  });

  it("blocks video cutting submit while time input is invalid", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();
    vi.mocked(startTaskFileAnalysis).mockResolvedValue({
      file_id: "video-file-1",
    } as never);
    vi.mocked(getTaskFileAnalysis).mockResolvedValue({
      msg: null,
      result: {
        duration_seconds: 65,
        video_stream: null,
      },
      status: "SUCCESS",
    } as never);

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: /Нарезка видео/i }));
    await user.click(screen.getByRole("button", { name: "Далее" }));

    const fileInput = await screen.findByLabelText(/Видео/i);
    await user.upload(
      fileInput,
      new File(["video"], "clip.mp4", { type: "video/mp4" }),
    );
    await screen.findByText(/Длительность видео: 01:05/);

    await user.click(screen.getByRole("button", { name: "Далее" }));

    const startInput = await screen.findByLabelText("Начало");
    await user.clear(startInput);
    await user.type(startInput, "abc");
    await user.click(screen.getByRole("button", { name: "Далее" }));

    expect(startInput).toHaveValue("abc");
    expect(
      screen.getByText("Введите время в формате ss, mm:ss или hh:mm:ss."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Исправьте время начала и конца диапазона."),
    ).toBeInTheDocument();
    expect(updateTaskParams).not.toHaveBeenCalled();
  });

  it("shows analyzed video duration as readable time", async () => {
    const user = userEvent.setup();

    mockSuccessfulDraftUpload();
    vi.mocked(startTaskFileAnalysis).mockResolvedValue({
      file_id: "video-file-1",
    } as never);
    vi.mocked(getTaskFileAnalysis).mockResolvedValue({
      msg: null,
      result: {
        duration_seconds: 3455.4,
        video_stream: null,
      },
      status: "SUCCESS",
    } as never);

    renderNewTaskPage();

    await user.click(screen.getByRole("button", { name: /Нарезка видео/i }));
    await user.click(screen.getByRole("button", { name: "Далее" }));

    const fileInput = await screen.findByLabelText(/Видео/i);
    await user.upload(
      fileInput,
      new File(["video"], "clip.mp4", { type: "video/mp4" }),
    );

    expect(
      await screen.findByText(/Длительность видео: 57:35/),
    ).toBeInTheDocument();
  });
});
