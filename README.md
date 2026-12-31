# Clean install test for Social by Horvyn

**What it does.** Every Monday, and whenever this folder changes, GitHub lends three brand-new
computers (a Mac with an Apple chip, an Intel Mac and a Windows PC), wipes them afterwards, and on
each one:

1. installs the Social by Horvyn package from GitHub, the same way a customer's Claude does;
2. installs the reel tools with nothing else on the computer visible (no Git, no Python);
3. makes one real reel from start to finish: a test client, two short videos with a computer
   voice, the client's look, the sample picture, the cut, the render and the 10 checks.

A fourth check makes sure, without logging in, that the customer login door answers the way Claude
expects. A fifth installs the package from a private copy, changes one line in that copy, and
checks that Claude's own update brings the change to the installed package (the real package is
never touched).

**Why it exists.** Horvyn has no spare computer and no second Claude account, and the team's
working laptops must not be touched. This proves the install and the reel work on a computer
that never had anything installed.

**What it cannot prove.** The clicks in the Claude app itself, logging in with a real customer
account, the automatic update timer (it only runs while someone is logged in), and how long a
€20 Claude plan lasts. Those stay with the first real customer.

**How to read it.** The project's Actions tab: green means every computer made a reel. Each run
keeps the finished reel and its pictures as proof (the "proof" files at the bottom of the run).

`drive_reel.py` plays Claude's part and follows the reel skill step by step. Nothing here is
installed on anybody's laptop.
