import { APIError } from "@/shared/api/http";
import { isAPIError } from "@/shared/lib/errors";
import { shouldPollTaskStatus } from "@/features/tasks/hooks/useTask";
import { shouldPollTaskList } from "@/features/tasks/hooks/useTaskList";
import {
  buildTaskCreatePayload,
  checkFileRules,
} from "@/features/tasks/lib/task-flow";
import { taskConfigs } from "@/features/tasks/config/task-config";
import type { TaskListItem, UploadedTaskFile } from "@/shared/api/contracts";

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

  it("polls the task list while at least one task is active", () => {
    const baseTask = {
      created_at: "",
      error: null,
      id: "task-1",
      msg: null,
      type: "SUBTITLING",
      updated_at: "",
    } satisfies Omit<TaskListItem, "status">;

    for (const status of [
      "CREATED",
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

    expect(
      shouldPollTaskList([
        {
          ...baseTask,
          status: "SUCCESS",
        },
        {
          ...baseTask,
          id: "task-2",
          status: "ERROR",
        },
        {
          ...baseTask,
          id: "task-3",
          status: "REJECT",
        },
      ]),
    ).toBe(false);
  });

  it("detects api errors", () => {
    expect(isAPIError(new APIError(401, "unauthorized"))).toBe(true);
    expect(isAPIError(new Error("boom"))).toBe(false);
  });
});
