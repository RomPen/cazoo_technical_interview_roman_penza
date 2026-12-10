#!/bin/sh
# Pick what the container runs: the pipeline (default), the dashboard, or any other command.
set -e

case "$1" in
    pipeline)
        shift
        exec heatwaves "$@"
        ;;
    dashboard)
        exec streamlit run src/heatwaves/dashboard.py \
            --server.address 0.0.0.0 --server.headless true --browser.gatherUsageStats false
        ;;
    *)
        exec "$@"
        ;;
esac
