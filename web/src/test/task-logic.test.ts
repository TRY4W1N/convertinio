import { APIError } from "@/shared/api/http";
import { isAPIError } from "@/shared/lib/errors";
import { shouldPollTaskStatus } from "@/features/tasks/hooks/useTask";
import {
  buildTaskCreatePayload,
  checkFileRules,
} from "@/features/tasks/lib/task-flow";
import { taskConfigs } from "@/features/tasks/config/task-config";
import type { UploadedTaskFile } from "@/shared/api/contracts";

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

  it("detects api errors", () => {
    expect(isAPIError(new APIError(401, "unauthorized"))).toBe(true);
    expect(isAPIError(new Error("boom"))).toBe(false);
  });
});
