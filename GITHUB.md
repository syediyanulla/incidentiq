# Publish from VS Code

Open the extracted repository root. Verify that README.md, ARCHITECTURE.md, compose.yaml, frontend and backend are siblings. Run the demo and tests described in README.md. The local credentials in compose.yaml are for the isolated demo only.

1. In VS Code open Source Control and select Initialize Repository.
2. Stage the project. Check the staged list includes .github/workflows/ci.yml, both package files, source, tests and documentation. Exclude real .env files, database files, environments and node_modules. The placeholder backend/.env.example belongs in Git.
3. Commit with a message such as “Implement device monitoring, incident rules and replay handling”.
4. Select Publish Branch or Publish to GitHub, sign in and choose a repository name. Choose private unless public sharing is appropriate. For a private repository, grant the reviewer access using their confirmed GitHub account.
5. Open the repository online, check the Actions run, diagram and README, and send the accessible repository URL. Confirm the reviewer can read the code and setup steps. Do not upload the assignment PDF, local logs or credentials.
