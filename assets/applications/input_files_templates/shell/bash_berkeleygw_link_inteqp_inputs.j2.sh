#!/bin/bash

# ---------------------------------------------------------------- #
#                                                                  #
#  Links the coarse-grid inputs of BerkeleyGW Inteqp               #
#                                                                  #
#  inteqp.cplx.x reads fixed file names from the job working       #
#  directory: WFN_co, the coarse-grid wavefunctions Sigma used     #
#  (WFN_inner), and eqp_co.dat, the quasiparticle energies Sigma   #
#  wrote (eqp1.dat). Runs after Sigma, so both targets exist.      #
#                                                                  #
# ---------------------------------------------------------------- #

set -e

# ln -s succeeds for a missing target, so check that Sigma produced its outputs
for required_file in WFN_inner eqp1.dat; do
    if [ ! -f "${required_file}" ]; then
        echo "${required_file} not found in $(pwd): did Sigma run?" >&2
        exit 1
    fi
done

ln -sf WFN_inner WFN_co
ln -sf eqp1.dat eqp_co.dat
