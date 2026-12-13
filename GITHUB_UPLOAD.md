# GitHub Upload Checklist

1. Create an empty GitHub repository named `AgentConnect`.
2. Open a terminal in this folder.
3. Review `.gitignore` and run `git status` after `git add .`.
4. Confirm `.env`, `*.db`, `.venv/`, and credential files are not staged.
5. Commit and push:

   ```bash
   git init
   git add .
   git status
   git commit -m "Initial AgentConnect project"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/AgentConnect.git
   git push -u origin main
   ```

Replace `YOUR_USERNAME` with your GitHub username. Do not paste API keys into source
files, README examples, commit messages, or issue discussions.
