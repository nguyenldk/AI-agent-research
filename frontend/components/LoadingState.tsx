type Props = { message?: string };

export function LoadingState({ message = "Loading…" }: Props) {
  return <div className="state-box state-loading">{message}</div>;
}
