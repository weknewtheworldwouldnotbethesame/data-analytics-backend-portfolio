# Pipeline Desk

A React workspace for a data analytics and backend portfolio. Track ingestion jobs from PostgreSQL, REST APIs, and CSV uploads, review their readiness, and monitor row volumes in a responsive dashboard.

## Run locally

Requires Node.js 22.12+ (or Node.js 20.19+).

```sh
npm install
npm run dev
```

Create and preview a production build:

```sh
npm run build
npm run preview
```

## Workspace features

- Submit the controlled form to add a named ingestion job with a source and positive whole row count. New jobs start queued.
- Search by name, source, or ID and filter by status. `filter()` selects jobs and `map()` renders reusable `JobCard` components.
- Change job statuses or remove jobs using React event handlers. Dashboard totals update immediately.
- Conditional rendering displays review guidance, validation feedback, and an `EmptyState` component when no jobs match or the workspace is empty.

The app uses in-memory React state. Refreshing restores the three starting records. It does not connect to databases, upload files, or execute ingestion jobs; source names describe the planned data origin.

## Walkthrough

1. Add a pipeline with a name, source, and row count. Check the new queued card and updated totals.
2. Search for its name, then filter by Queued. Change its status to Ready and observe the filtered list and metrics update.
3. Search for a nonexistent name to see the conditional message, then select Clear filters.
4. Remove all jobs to see the empty workspace message. Add a new job to display the list again.
5. Try submitting blank fields or a negative/fractional row count; the form prevents invalid submissions.

## Project structure

`src/App.jsx` contains the workspace, submission and event handlers, and reusable card/empty-state components. `src/styles.css` provides responsive styling and keyboard focus indicators. `src/main.jsx` mounts the application.

This folder can be committed as part of the portfolio repository. The ignore file excludes installed dependencies, generated builds, and environment files.
