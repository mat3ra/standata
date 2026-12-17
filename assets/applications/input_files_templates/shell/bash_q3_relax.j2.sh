#!/bin/bash

# ---------------------------------------------------------------- #
#                                                                  #
#  Fixed-cell relaxation with Quantum 3xplorer (q3)                #
#                                                                  #
#  Relaxes the ionic positions of the structure the preceding q3   #
#  unit ran, in q3_scf.yml, with ASE BFGS on q3 forces (q3.        #
#  workflows.relax.run_relax_workflow). Runs inside the q3         #
#  container, which ships the q3 Python package.                   #
#                                                                  #
#  Edit FORCE_THRESHOLD_EV_PER_ANGSTROM and MAXIMUM_STEPS in       #
#  relax.py to tune the convergence.                               #
#                                                                  #
# ---------------------------------------------------------------- #

# sets EXEC_CMD to the q3 container execution command
module load q3

# run the relaxation (relax.py, the second input of this unit)
# inside the q3 container
$EXEC_CMD python relax.py
