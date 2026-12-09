CREATE TABLE schedule_history(
    schedule uuid NOT NULL REFERENCES schedules ON DELETE CASCADE,
    executed timestamptz NOT NULL, result text NOT NULL,
    PRIMARY KEY(schedule,executed)
);
