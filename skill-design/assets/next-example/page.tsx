"use client";

import { useRef, useState, type FormEvent } from "react";

const styles = [
  ["soft", "Мягкая"],
  ["precise", "Точная"],
  ["expressive", "Выразительная"],
  ["focused", "Фокусная"],
  ["compact", "Компактная"],
];
const themes = [
  ["light", "Светлая"],
  ["dark", "Тёмная"],
  ["neutral", "Серая"],
];

export default function Page() {
  const [style, setStyle] = useState("precise");
  const [theme, setTheme] = useState("light");
  const [details, setDetails] = useState(false);
  const [name, setName] = useState("Рабочий проект");
  const [result, setResult] = useState<"idle" | "error" | "valid">("idle");
  const nameInput = useRef<HTMLInputElement>(null);
  const invalid = result === "error";
  const compact = style === "compact";

  function checkProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!name.trim()) {
      setResult("error");
      nameInput.current?.focus();
      return;
    }
    setResult("valid");
  }

  return (
    <div className="workspace">
      <aside className="panel" aria-labelledby="appearance">
        <h2 id="appearance">Оформление</h2>
        <label>
          Стилистика
          <select
            value={style}
            onChange={(event) => {
              const value = event.currentTarget.value;
              document.documentElement.dataset.designStyle = value;
              setStyle(value);
            }}
          >
            {styles.map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </label>
        <label>
          Тема
          <select
            value={theme}
            onChange={(event) => {
              const value = event.currentTarget.value;
              document.documentElement.dataset.designTheme = value;
              setTheme(value);
            }}
          >
            {themes.map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </label>
      </aside>

      <main>
        <header>
          <h1>Настройки проекта</h1>
          <p>Проверка выполняется в браузере. Данные не отправляются на сервер.</p>
        </header>
        {compact && (
          <section className="panel summary" aria-labelledby="progress">
            <div>
              <h2 id="progress">Готовность демопроекта</h2>
              <strong className="metric">72%</strong>
            </div>
            <button
              type="button"
              aria-expanded={details}
              aria-controls="project-details"
              onClick={() => setDetails(!details)}
            >
              {details ? "Свернуть" : "Подробности"}
            </button>
          </section>
        )}
        <form
          id="project-details"
          className="panel"
          hidden={compact && !details}
          noValidate
          onSubmit={checkProject}
        >
          <div className="field">
            <label htmlFor="project-name">Название проекта</label>
            <input
              ref={nameInput}
              id="project-name"
              required
              maxLength={80}
              value={name}
              aria-invalid={invalid}
              aria-describedby={invalid ? "name-error name-hint" : "name-hint"}
              onChange={(event) => {
                setName(event.currentTarget.value);
                setResult("idle");
              }}
            />
            <p id="name-hint">Обязательное поле. До 80 символов.</p>
            {invalid && <p id="name-error" role="alert">Укажите название проекта.</p>}
          </div>
          <div className="actions">
            <button type="submit">Проверить настройки</button>
            <p role="status">{result === "valid" && "Настройки проверены."}</p>
          </div>
        </form>
      </main>
    </div>
  );
}
