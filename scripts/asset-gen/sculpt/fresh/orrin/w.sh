#!/bin/bash
for i in $(seq 115); do [ -f t/$1.done ] && { echo done $(cat t/$1.done); exit; }; sleep 1; done; echo waiting; tail -1 t/$1.log
