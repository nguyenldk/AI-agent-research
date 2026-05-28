type Props = { message: string };

export function EmptyState({ message }: Props) {
  return <div className="state-box state-empty">{message}</div>;
}
