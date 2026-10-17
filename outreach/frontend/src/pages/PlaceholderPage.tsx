import { EmptyState, PageHeader } from "../components";

export function PlaceholderPage({ title }: { title: string }) {
  return (
    <div>
      <PageHeader title={title} />
      <EmptyState title="Nothing here yet">
        This section arrives in a later phase.
      </EmptyState>
    </div>
  );
}
