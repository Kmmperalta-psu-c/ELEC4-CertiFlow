# Proposed pipeline (not yet implemented in full)
```mermaid
flowchart LR
 A[Acquire CSV] --> B[Validate]
 B --> C[Clean]
 C --> D[Process certificates]
 D --> E[Store]
 E --> F[Serve and visualize]
```
Only CSV acquisition exists in this starter.
