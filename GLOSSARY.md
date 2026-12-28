# BloodTable Glossary

- **Dataset**: A single local file (CSV, TSV, SQLite database, Arrow IPC/Feather v2 file, or Apache Parquet file) opened read-only for inspection or querying.
- **Dataset Format**: The detected container representation of a Dataset (`Csv`, `Tsv`, `Sqlite`, `ArrowIpc`, `Parquet`), resolved from magic bytes first and file extension as fallback.
- **Table Target**: A named logical table or view inside a multi-table Dataset (SQLite), or the implicit single table of a flat file Dataset (CSV, TSV, Arrow IPC, Parquet).
- **Schema**: The ordered list of column names, logical/physical type labels, and nullability markers for a Table Target.
- **Column Stats**: Exact or bounded summary metrics for one column of a Table Target (row count, null count, min, max, and optional exact sum for numeric columns).
- **Row Slice**: A contiguous, bounded window of decoded rows `(offset, limit)` formatted for human or agent inspection.
- **Query Filter**: A typed comparison predicate or read-only SQL query applied to a Table Target to select or aggregate matching rows without mutating the source file.
- **Viewport**: The currently visible range of rows and columns in the native GPU window, backed by contiguous row heights and a pinned header row.
- **Safety Budget**: Explicit upper bounds on file reads, decompressed bytes, message length, returned rows, returned cells, and response payload size enforced when opening untrusted local files.
- **Root Scope**: The set of allowed directory roots confining path resolution (including symlink targets) for MCP and sandboxed local queries.
