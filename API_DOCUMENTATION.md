# API Documentation (v9, 167 routes)

Auth required for all /api/* except health/auth/emergency-resources.
Writes need X-CSRF-Token header. Interactive docs at /docs (non-prod).
Key groups: /api/chat(+stream,history,clear), /api/tasks(+run,timeline),
/api/memory(+relevant,typed,forget), /api/research(+deep,fetch),
/api/browser/(status,extract,action), /api/builder/*, /api/studio/*,
/api/files/*, /api/skills(+run,test), /api/schedules, /api/agents/*,
/api/v8/(registry,models,plan,runs,execute,cancel,resume,context),
/api/v9/workflows(+run,runs,run-due), /api/v9/system/health,
/api/v9/data/(analyse,chart), /api/v9/research/verify-citations,
/api/v9/builder/validate, /api/v9/memory/(export,import),
/api/admin/* (backup/restore/invitations/users), /api/emergency/*.
Errors: 401 login, 403 CSRF/permission, 400 validation, 404 not owned.
