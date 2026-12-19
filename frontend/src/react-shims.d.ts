// Minimal typings so the project type-checks without @types/react (no npm install needed).
// If you run `npm install` (with @types/react) you can delete this file.
declare module "react" {
  export function useState<T>(init: T | (() => T)): [T, (v: T | ((p: T) => T)) => void];
  export function useEffect(fn: () => void | (() => void), deps?: unknown[]): void;
  export function useCallback<T extends (...a: any[]) => any>(fn: T, deps: unknown[]): T;
  export function useRef<T>(init: T): { current: T };
  export const StrictMode: any;
  export const Fragment: any;
}
declare module "react-dom/client" { export function createRoot(el: Element): { render(node: any): void } }
declare module "react/jsx-runtime" { export const jsx: any; export const jsxs: any; export const Fragment: any; }
declare namespace JSX {
  interface IntrinsicElements { [name: string]: any }
  interface IntrinsicAttributes { key?: any }
  type Element = any;
}
