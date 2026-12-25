#!/usr/bin/env bash
# Changes that we suggest for the released code. The demo applies them to a copy (see --version).
#
#   docker/suggested_fixes.sh <folder with the code> [start] [gen_final] [errors] [empty]        (default: all four)
#
#   start      open utils/ instead of functions/, the name before the last commit (issue 1)
#   gen_final  do not read output_with_error.txt as a numbered output
#   errors     use only outputs/output_with_error.txt, and write outputs/output_<n>.txt with a slash
#   empty      empty outputs/ before each task, so that final_output.txt has no lines of the task before
set -euo pipefail
code=$1
shift
steps=${*:-start gen_final errors empty}
mapfile -t files < <(find "$code" -name '*.py' -type f)

for step in $steps; do
  case $step in
    start)
      sed -i -E "s#functions/actions\.py#utils/actions.py#; s#from functions\.#from utils.#" "${files[@]}" ;;
    gen_final)
      sed -i "s#f\.endswith('\.txt')\]#f.endswith('.txt') and f != 'output_with_error.txt']#" "${files[@]}" ;;
    errors)
      sed -i -E "s#(LLM_KG|LLM_KG_Human)/output_with_error#\1/outputs/output_with_error#g; s#/outputs\.output_#/outputs/output_#" "${files[@]}" ;;
    empty)
      for framework in LLM_only LLM_KG LLM_KG_Human; do
        for file in "${files[@]}"; do
          case $file in
            */"$framework"/stitching_everything_exp.py)
              sed -i -E "/^def $framework\(/a\\    delete_folder_contents(\"./$framework/outputs\")" "$file" ;;
          esac
        done
      done ;;
    *) echo "unknown step: $step" >&2; exit 2 ;;
  esac
done
