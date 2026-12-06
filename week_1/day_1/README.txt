git clone https://github.com/ashok-agentic-ai/assignments.git
cd assignments

#setup python virtual env
python -m venv .venv
cd .venv/Scripts
activate
# back to assignments root folder
cd ../.. 

python .\week_1\day_1\src\vendor_spend.py
python .\week_1\day_1\src\approval_queue.py

#exit the virtual env
deactivate
