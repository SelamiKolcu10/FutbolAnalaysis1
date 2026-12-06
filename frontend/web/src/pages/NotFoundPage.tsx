import { Link } from "react-router";
import { EmptyState } from "../components/States";
import { useDocumentTitle } from "../platform/hooks";

export function NotFoundPage() {
  useDocumentTitle("Sayfa bulunamadı");
  return (
    <EmptyState title="Sayfa bulunamadı">
      <p>
        Adres yanlış ya da sayfa taşınmış olabilir. <Link to="/">Takımlar listesine dönün.</Link>
      </p>
    </EmptyState>
  );
}
