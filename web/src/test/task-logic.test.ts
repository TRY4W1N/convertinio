import { APIError } from "@/shared/api/http";
import { isAPIError } from "@/shared/lib/errors";
import { shouldPollTaskStatus } from "@/features/tasks/hooks/useTask";
import { shouldPollTaskList } from "@/features/tasks/hooks/useTaskList";
import {
  buildTaskCreatePayload,
  buildTaskSummary,
  checkFileRules,
} from "@/features/tasks/lib/task-flow";
import {
  buildCuttingRange,
  formatAnalysisDurationLabel,
  validateCuttingRange,
} from "@/features/tasks/lib/video-cutting";
import { taskConfigs } from "@/features/tasks/config/task-config";
import type { TaskListItem, UploadedTaskFile } from "@/shared/api/contracts";
import { formatDurationLabel, parseDurationInput } from "@/shared/lib/format";

describe("task logic", () => {
  it("builds typed params for subtitling", () => {
    expect(
      buildTaskCreatePayload("SUBTITLING", {
        font_size: 24,
      }),
    ).toEqual({ font_size: 24 });
  });

  it("marks video cutting as available", () => {
    expect(taskConfigs.VIDEO_CUTTING.disabled).toBeUndefined();
  });

  it("formats duration values for human-readable cutting controls", () => {
    expect(formatDurationLabel(7, 7)).toBe("7 с");
    expect(formatDurationLabel(65, 65)).toBe("01:05");
    expect(formatDurationLabel(3723, 3723)).toBe("01:02:03");
  });

  it("parses human-readable duration input", () => {
    expect(parseDurationInput("9")).toBe(9);
    expect(parseDurationInput("01:05")).toBe(65);
    expect(parseDurationInput("01:02:03")).toBe(3723);
    expect(parseDurationInput("1.25")).toBe(1.25);
    expect(parseDurationInput("01:99")).toBeNull();
    expect(parseDurationInput("abc")).toBeNull();
  });

  it("summarizes video cutting range with readable time labels", () => {
    expect(
      buildTaskSummary(
        {
          end_seconds: 65,
          start_seconds: 5,
        },
        "VIDEO_CUTTING",
      ),
    ).toContainEqual({
      label: "Диапазон",
      value: "00:05 - 01:05",
    });
  });

  it("validates video cutting range boundaries", () => {
    expect(validateCuttingRange(null, 65)).toBe("Диапазон пока недоступен.");
    expect(validateCuttingRange({ end: 10, start: -1 }, 65)).toBe(
      "Начало диапазона не может быть отрицательным.",
    );
    expect(validateCuttingRange({ end: 10, start: 10 }, 65)).toBe(
      "Конец диапазона должен быть больше начала.",
    );
    expect(validateCuttingRange({ end: 70, start: 10 }, 65)).toBe(
      "Диапазон выходит за пределы длительности видео.",
    );
    expect(validateCuttingRange({ end: 20, start: 10 }, 65)).toBeNull();
  });

  it("clamps video cutting range updates", () => {
    expect(buildCuttingRange({ end: 10, start: 2 }, "start", 12, 65)).toEqual({
      end: 10,
      start: 9.9,
    });
    expect(buildCuttingRange({ end: 10, start: 2 }, "end", 100, 65)).toEqual({
      end: 65,
      start: 2,
    });
    expect(buildCuttingRange({ end: 10, start: 2 }, "end", 2, 65)).toEqual({
      end: 2.1,
      start: 2,
    });
  });

  it("formats analyzed video duration as readable time", () => {
    expect(formatAnalysisDurationLabel(3455.4)).toBe("57:35");
  });

  it("checks joining file rules", () => {
    const files: UploadedTaskFile[] = [
      {
        created_at: "",
        filename: "a.mp4",
        id: "1",
        status: "uploaded",
        task_id: "task",
        typeof: "VIDEO",
        updated_at: "",
      },
      {
        created_at: "",
        filename: "b.mp4",
        id: "2",
        status: "uploaded",
        task_id: "task",
        typeof: "VIDEO",
        updated_at: "",
      },
    ];

    expect(checkFileRules("VIDEO_JOINING", files)).toBe(true);
  });

  it("polls only active task statuses", () => {
    expect(shouldPollTaskStatus("PROCESSING")).toBe(true);
    expect(shouldPollTaskStatus("SUCCESS")).toBe(false);
  });

  it("polls the task list while at least one task is server-driven", () => {
    const baseTask = {
      created_at: "",
      error: null,
      id: "task-1",
      msg: null,
      type: "SUBTITLING",
      updated_at: "",
    } satisfies Omit<TaskListItem, "status">;

    expect(shouldPollTaskList()).toBe(false);
    expect(shouldPollTaskList([])).toBe(false);

    for (const status of [
      "READY_TO_QUEUE",
      "IN_QUEUE",
      "PROCESSING",
    ] as const) {
      expect(
        shouldPollTaskList([
          {
            ...baseTask,
            status: "SUCCESS",
          },
          {
            ...baseTask,
            id: "task-2",
            status,
          },
        ]),
      ).toBe(true);
    }

    for (const status of ["CREATED", "SUCCESS", "ERROR", "REJECT"] as const) {
      expect(
        shouldPollTaskList([
          {
            ...baseTask,
            status,
          },
        ]),
      ).toBe(false);
    }
  });

  it("detects api errors", () => {
    expect(isAPIError(new APIError(401, "unauthorized"))).toBe(true);
    expect(isAPIError(new Error("boom"))).toBe(false);
  });
});
