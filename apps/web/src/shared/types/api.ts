export type HealthResponse = {
  status: "ok" | "degraded";
  service: string;
  database: string;
  redis: string;
  gemini_model: string;
};

export type ApiMessage = {
  message: string;
};
