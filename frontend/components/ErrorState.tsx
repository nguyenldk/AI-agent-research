type Props = { title?: string; message: string };

export function ErrorState({ title = "Something went wrong", message }: Props) {
  return (
    <div className="state-box state-error" role="alert">
      <strong>{title}</strong>
      <p style={{ margin: "0.5rem 0 0" }}>{message}</p>
    </div>
  );
}
