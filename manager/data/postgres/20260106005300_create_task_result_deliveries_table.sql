-- migrate:up
CREATE TABLE task_result_deliveries (
    id UUID NOT NULL,
    task_result_id UUID NOT NULL,
    channel task_result_delivery_channel NOT NULL,
    status task_result_delivery_status NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT pk_task_result_deliveries PRIMARY KEY (id),
    CONSTRAINT fk_task_result_deliveries_task_results FOREIGN KEY (task_result_id) REFERENCES task_results (id) ON DELETE CASCADE,
    CONSTRAINT uq_task_result_deliveries_task_result_id_channel UNIQUE (task_result_id, channel)
);

CREATE INDEX idx_task_result_deliveries_channel_status ON task_result_deliveries (channel, status);

-- migrate:down
DROP TABLE task_result_deliveries;
