import { useMutation, useQueryClient } from "@tanstack/react-query";
import { FormEvent, useState } from "react";
import { login, register } from "../features/auth/api";
import { Button } from "../shared/components/Button";
import { Input } from "../shared/components/Input";
import { ApiError, setAccessToken } from "../shared/api/apiClient";

// 로그인과 일반 사용자 회원가입 화면
type LoginPageProps = {
  onLogin: () => void;
};

export function LoginPage({ onLogin }: LoginPageProps) {
  const queryClient = useQueryClient();
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const loginMutation = useMutation({
    mutationFn: login,
    onSuccess: (data) => {
      setAccessToken(data.access_token);
      void queryClient.invalidateQueries();
      onLogin();
    },
  });
  const registerMutation = useMutation({
    mutationFn: register,
    onSuccess: () => {
      // 회원가입 결과를 사용자가 확인하도록 자동 로그인하지 않고 로그인 화면으로 전환
      setMode("login");
      setName("");
      setPassword("");
      setDateOfBirth("");
      setSuccessMessage("회원가입이 완료되었습니다. 로그인해주세요.");
    },
  });

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSuccessMessage("");
    if (mode === "login") {
      loginMutation.mutate({ email, password });
      return;
    }
    registerMutation.mutate({
      name,
      email,
      password,
      dateOfBirth: dateOfBirth || null,
    });
  }

  function changeMode(nextMode: "login" | "signup") {
    // 화면을 전환할 때 이전 요청의 성공·실패 상태가 남지 않게 초기화
    setMode(nextMode);
    setSuccessMessage("");
    loginMutation.reset();
    registerMutation.reset();
  }

  const activeMutation = mode === "login" ? loginMutation : registerMutation;
  const errorMessage = activeMutation.error instanceof ApiError
    ? activeMutation.error.message
    : mode === "login"
      ? "로그인에 실패했습니다."
      : "회원가입에 실패했습니다.";
  const isSubmitDisabled =
    activeMutation.isPending ||
    !email ||
    !password ||
    (mode === "signup" && !name);

  return (
    <section className="w-full max-w-[420px] rounded-lg border border-zinc-200 bg-white px-6 py-7 shadow-[0_12px_30px_rgba(24,24,27,0.06)] sm:px-8 sm:py-8">
      <div>
        <h2 className="text-2xl font-semibold text-zinc-950">
          {mode === "login" ? "로그인" : "회원가입"}
        </h2>
        <p className="mt-2 text-sm text-zinc-500">사내 업무 공간에 접속하세요.</p>
        <div
          aria-label="계정 메뉴"
          className="mt-6 grid grid-cols-2 rounded-md bg-zinc-100 p-1 text-sm"
          role="group"
        >
          <button
            aria-pressed={mode === "login"}
            className={`h-9 rounded font-medium transition-colors ${mode === "login" ? "bg-white text-zinc-950 shadow-sm" : "text-zinc-500 hover:text-zinc-800"}`}
            onClick={() => changeMode("login")}
            type="button"
          >
            로그인
          </button>
          <button
            aria-pressed={mode === "signup"}
            className={`h-9 rounded font-medium transition-colors ${mode === "signup" ? "bg-white text-zinc-950 shadow-sm" : "text-zinc-500 hover:text-zinc-800"}`}
            onClick={() => changeMode("signup")}
            type="button"
          >
            회원가입
          </button>
        </div>
      </div>
      <form className="mt-6 grid gap-4" onSubmit={handleSubmit}>
        {mode === "signup" && (
          <label className="grid gap-2 text-sm font-medium text-zinc-700" htmlFor="signup-name">
            이름
            <Input
              autoComplete="name"
              className="h-11 w-full border-zinc-300 focus:border-emerald-700 focus:ring-2 focus:ring-emerald-700/10"
              id="signup-name"
              onChange={(event) => setName(event.target.value)}
              placeholder="이름 입력"
              value={name}
            />
          </label>
        )}
        <label className="grid gap-2 text-sm font-medium text-zinc-700" htmlFor="login-email">
          이메일
          <Input
            autoComplete="email"
            className="h-11 w-full border-zinc-300 focus:border-emerald-700 focus:ring-2 focus:ring-emerald-700/10"
            id="login-email"
            onChange={(event) => setEmail(event.target.value)}
            placeholder="name@company.com"
            type="email"
            value={email}
          />
        </label>
        <label className="grid gap-2 text-sm font-medium text-zinc-700" htmlFor="login-password">
          비밀번호
          <Input
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            className="h-11 w-full border-zinc-300 focus:border-emerald-700 focus:ring-2 focus:ring-emerald-700/10"
            id="login-password"
            onChange={(event) => setPassword(event.target.value)}
            placeholder="비밀번호 입력"
            type="password"
            value={password}
          />
        </label>
        {mode === "signup" && (
          <label className="grid gap-2 text-sm font-medium text-zinc-700" htmlFor="signup-date-of-birth">
            생년월일 (선택)
            <Input
              className="h-11 w-full border-zinc-300 focus:border-emerald-700 focus:ring-2 focus:ring-emerald-700/10"
              id="signup-date-of-birth"
              onChange={(event) => setDateOfBirth(event.target.value)}
              type="date"
              value={dateOfBirth}
            />
          </label>
        )}
        {successMessage && <p className="text-sm text-emerald-700">{successMessage}</p>}
        {activeMutation.isError && <p className="text-sm text-red-600">{errorMessage}</p>}
        <Button
          className="mt-1 h-11 w-full bg-emerald-700 hover:bg-emerald-800 disabled:bg-zinc-300"
          disabled={isSubmitDisabled}
          type="submit"
        >
          {activeMutation.isPending
            ? mode === "login" ? "로그인 중" : "가입 중"
            : mode === "login" ? "로그인" : "회원가입"}
        </Button>
      </form>
    </section>
  );
}
