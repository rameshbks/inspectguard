# Independent reproduction (about 1 hour, mostly waiting)

Needs: Linux, macOS or Windows with WSL (Ubuntu); Python 3.11+; git; ~4 GB free disk (batches are unpacked one at a time).

1. Get the code (repository access: ask the authors for a collaborator invite until it is public):

       git clone https://github.com/rameshbks/inspectguard && cd inspectguard

2. Install the pinned dependencies in a fresh environment:

       python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

3. Put the 7 archives `inspectguard_*.zip` and `SHA256SUMS.txt` (Zenodo 10.5281/zenodo.24903122) in one folder, e.g.
   `~/zen`, and check them:

       (cd ~/zen && sha256sum -c SHA256SUMS.txt)

4. Run everything (unit tests, rule v3 on all 52 primary runs, S8 and S8b scoring; ~40 min):

       ./reproduce.sh ~/zen

5. Send back `reproduce.log`. Every comparison line must end in `True`, and the last line must be
   `REPRODUCTION COMPLETE`. Note your OS, Python version and the commit (`git rev-parse HEAD`).
