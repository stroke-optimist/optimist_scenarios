"""Functions to gather data for a scenario."""
import pandas as pd
import numpy as np


def round_values(x, b=5):
    """Round values to centre of nearest five, e.g. 4 --> 2.5."""
    return b * 0.5 + (x // b) * b


def build_treatment_times(df_geo, series_pathway, df_col_setup):
    for col_combo, (col_travel, col_pathway, _) in df_col_setup.iterrows():
        df_geo[col_combo] = df_geo[col_travel] + series_pathway[col_pathway]
    # Round the treatment times:
    combo_cols = df_col_setup.index.values.tolist()
    new_cols = [f'{c}_round' for c in combo_cols]
    df_geo[new_cols] = round_values(df_geo[combo_cols])
    return df_geo


def merge_in_outcomes(df_lsoa, df_outcomes, cols_times_lsoa, cols_times_outcomes, scen=''):
    """Gather outcomes that match the times in the LSOA-level data.
    """
    # Reset the index to prevent the data being overwritten after merge.
    df = pd.merge(
        df_lsoa.reset_index(),
        df_outcomes,
        left_on=cols_times_lsoa,
        right_on=cols_times_outcomes,
        how='left',
    )
    df = df.set_index('LSOA')
    df = df.drop(columns=cols_times_outcomes)

    if len(scen) > 0:
        rename_dict = dict([(c, f'{scen}_{c}') for c in df_outcomes.columns])
        df = df.rename(columns=rename_dict)
    return df


def merge_in_all_outcomes(df_lsoa, df_outcomes, scenarios_here):
    """Wrapper for merge_in_outcomes for multiple redirection options.
    """
    df_lsoa = df_lsoa.copy()
    # Columns in the outcomes data:
    cols_times_outcomes = ['time_to_ivt', 'time_to_mt']
    cols_times_outcomes_mt_only = [cols_times_outcomes[1]]
    cols_outcomes_mt_only = [c for c in df_outcomes.columns if 'lvo_mt' in c]
    cols_outcomes_ivt_mt = [c for c in df_outcomes.columns
                            if c not in cols_outcomes_mt_only]
    
    dict_separate_mt = {'nearest_csc': 0, 'usual_care': 1, 'speedy_reject': 1,
                        'speedy_redirect': 0}
    
    for scen in scenarios_here:
        
        if dict_separate_mt[scen] == 1:
            cols_times_mt_only = [f'{scen}_time_to_mt_no_ivt_round']
            cols_times_mt_ivt = [f'{scen}_time_to_ivt_round',
                                 f'{scen}_time_to_mt_after_ivt_round']
            # First copy over the IVT-only and IVT&MT data:
            df_lsoa = merge_in_outcomes(
                df_lsoa,
                df_outcomes[cols_outcomes_ivt_mt],
                cols_times_lsoa=cols_times_mt_ivt,
                cols_times_outcomes=cols_times_outcomes,
                scen=scen
            )
            # Now copy over the MT-only data:
            # Keep drop_duplicates because the same MT time will appear
            # multiple times with different times to IVT.
            df_lsoa = merge_in_outcomes(
                df_lsoa,
                df_outcomes[cols_times_outcomes_mt_only + cols_outcomes_mt_only].drop_duplicates(),
                cols_times_lsoa=cols_times_mt_only,
                cols_times_outcomes=cols_times_outcomes_mt_only,
                scen=scen
            )
        else:
            cols_treat = [f'{scen}_time_to_ivt_round',
                          f'{scen}_time_to_mt_round']
            df_lsoa = merge_in_outcomes(
                df_lsoa,
                df_outcomes,
                cols_times_lsoa=cols_treat,
                cols_times_outcomes=cols_times_outcomes,
                scen=scen
            )
    return df_lsoa