# %%
import numpy as np
import pandas as pd
from optbinning import OptimalBinning
from scipy.stats._stats import _kendall_dis
import openpyxl
import pickle
import matplotlib.pyplot as plt
import os
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.utils import get_column_letter
from openpyxl import formatting, styles
from openpyxl.styles import Alignment
from os import path
import shutil
import statsmodels.api as sm
from sklearn.metrics import roc_curve, roc_auc_score
from matplotlib.ticker import PercentFormatter
from sklearn.utils import resample


def create_folder(folder_path):
    """This function creates folder according to specified path

    If folder already exists, then no adjustments are performed.

    Args:
        folder_path (str): path of folder to be created
    """
    # create output folder
    # check if directory exists
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)


def create_binning_folder(folder_path, overwrite=False, suffix="_"):
    """creates dedicated folder for binning result

    If overwrite = False and folder already exists then suffix is used to appedn
    folder path until the obtained path doesn't exist

    Args:
        folder_path (str): folder path
        overwrite (bool, optional): should be folder overwritten if exists. Defaults to False.
        suffix (str, optional): suffix of folder name that is used if folder with such name already exists. Defaults to '_'.

    Returns:
        str: path of created folder
    """
    # check if directory exists
    if not os.path.exists(folder_path):
        # if not exist just create folder
        os.makedirs(folder_path)
    else:
        if overwrite:
            # remove folder content
            print("Overwritting content of folder: " + folder_path)
            # remove whole folder
            shutil.rmtree(folder_path)
            # create folder
            os.makedirs(folder_path)
        else:
            folder_path_orig = folder_path
            while os.path.exists(folder_path):
                # add suffix (until it find folder that doesn't exist)
                folder_path = folder_path + str(suffix)
            print(
                "Folder: {} already exists. The following folder: {} will be considered.".format(
                    folder_path_orig, folder_path
                )
            )
            # create folder
            os.makedirs(folder_path)

    return folder_path


def test_somers_d(input_sample, x_column, y_column):
    """Test: Somer's D

    For details see https://en.wikipedia.org/wiki/Somers%27_D​

    Args:
        input_sample (pd.DataFrame): considered sample
        x_column (str): name of column, corresponding to variable X
        y_column (str): name of column, corresponding to variable Y

    Returns:
        pd.DataFrame: summary of results
    """
    # extract relevant arrays
    x_array = input_sample[x_column]
    y_array = input_sample[y_column]

    # helper function
    def count_rank_tie(ranks):
        cnt = np.bincount(ranks).astype("int64", copy=False)
        cnt = cnt[cnt > 1]
        return (cnt * (cnt - 1) // 2).sum()

    x_array = np.asarray(x_array)
    y_array = np.asarray(y_array)

    # check number of unique values in x_array:
    if len(np.unique(x_array)) <= 1:
        sd = float(np.nan)
    else:
        size = x_array.size

        # sort y_array (extract rank)
        y_rank = np.argsort(y_array)
        # reorder both arrays based on this rank
        x_array, y_array = x_array[y_rank], y_array[y_rank]
        # convert y to dense rank
        y_array = np.r_[True, y_array[1:] != y_array[:-1]].cumsum(dtype=np.intp)

        # same x_array
        x_rank = np.argsort(x_array, kind="mergesort")
        x_array, y_array = x_array[x_rank], y_array[x_rank]
        x_array = np.r_[True, x_array[1:] != x_array[:-1]].cumsum(dtype=np.intp)

        # discordant pairs
        dis = _kendall_dis(x_array, y_array)

        obs = np.r_[
            True, (x_array[1:] != x_array[:-1]) | (y_array[1:] != y_array[:-1]), True
        ]
        cnt = np.diff(np.where(obs)[0]).astype("int64", copy=False)

        # joint ties
        n_tie = (cnt * (cnt - 1) // 2).sum()
        # ties in x, stats
        x_tie = count_rank_tie(x_array)
        # ties in y, stats
        y_tie = count_rank_tie(y_array)

        tot = (size * (size - 1)) // 2

        # calculate Somers' D
        # Note that tot = con + dis + (xtie - ntie) + (ytie - ntie) + ntie
        #               = con + dis + xtie + ytie - ntie
        # con_minus_dis = tot - xtie - ytie + ntie - 2 * dis
        sd = (tot - x_tie - y_tie + n_tie - 2 * dis) / (tot - x_tie)

    # output as df
    sd = pd.DataFrame({"SD": [sd]})

    return sd


def bin_ov_helper(x, target_col="TARGET_12M"):
    """Create overview of binning

    Args:
        x (pd.DataFrame): subset of dataframe corresponding to one bin
        target_col (str, optional): name of target column. Defaults to config.target.

    Returns:
        pd.Series: bin overview
    """
    return pd.Series(
        {
            "Count": len(x.index),
            "Count (%)": len(x.index),
            "Non-event": sum(x[target_col] == 0),
            "Event": sum(x[target_col]),
            "Event rate": sum(x[target_col]) / len(x.index),
        }
    )


def format_cells(ws, cell_range, cell_format):
    # loop over cell_range
    for cell in ws[cell_range]:
        cell[0].number_format = cell_format

    return ws


def _merge_cells(ws, obj, col, row_count):
    obj = obj.copy(deep=True)

    # loop over rows
    col_name = get_column_letter(obj.columns.get_loc(col) + 1)

    # groups to be merged
    obj.loc[:, "{}_rnk_group".format(col)] = obj[col].ne(obj[col].shift()).cumsum()
    # corresponding cells
    obj.loc[:, "{}_cell_nm".format(col)] = [
        "{}{}".format(col_name, key)
        for key in range(row_count + 2, row_count + len(obj.index) + 2)
    ]

    for gr in obj["{}_rnk_group".format(col)].unique():
        gr_sub = list(
            obj.loc[obj["{}_rnk_group".format(col)] == gr, "{}_cell_nm".format(col)]
        )
        if len(gr_sub) > 0:
            # perform merging
            cell_range = "{}:{}".format(gr_sub[0], gr_sub[-1])
            ws.merge_cells(cell_range)
            # center
            top_left_cell = ws[gr_sub[0]]
            top_left_cell.alignment = Alignment(horizontal="center", vertical="center")

    return ws


def add_title(text, level, position, ws, row_count):
    if level > 4:
        level = 4
    style = "Headline {}".format(level)
    # add title
    ws[position].value = text
    ws[position].style = style
    # increase row_count
    row_count += 1

    return ws, row_count


def adjust_width(ws, max_width=65):
    def as_text(value):
        if value is None:
            return ""
        return str(value)

    for column_cells in ws.columns:
        length = max(len(as_text(cell.value)) for cell in column_cells)
        if length < 10:
            length = min((length + 2) * 1.40, max_width)
        else:
            length = min((length + 2) * 1.25, max_width)
        ws.column_dimensions[get_column_letter(column_cells[0].column)].width = length

    return ws


def single_output_xlsx_fig(obj, ws, row_count, output_folder_fig, output_name):
    """​Save single figure to excel

    Figure is firsly saved to output_folder_fig and then this figure is added to ws at position [A, row_count + 1]

    Args:
        obj (matplotlib.pyplot.figure): figure to be saved
        ws (openpyxl object): excel worksheet object of openpyxl
        row_count (int): to which row should be figure saved (will be saved to row_count + 1)
        output_folder_fig (str): folder to which figure should be saved
        output_name (str): name of figure file

    Returns:
        tuple: openpyxl worksheet: updated excel worksheet, updated row count (position of end of the figure)
    """
    # matplotlib figure
    if isinstance(obj, plt.Figure):
        # get height
        h = list(obj.get_size_inches() * obj.dpi)[1]
        # save fig
        # obj.savefig('{}/{}{:d}.png'.format(output_folder_fig, output_name, i))

        i = 0
        while os.path.exists("{}/{}{:d}.png".format(output_folder_fig, output_name, i)):
            i += 1
        obj.savefig("{}/{}{:d}.png".format(output_folder_fig, output_name, i))
        plt.cla()
        plt.close(obj)

        img = openpyxl.drawing.image.Image(
            "{}/{}{:d}.png".format(output_folder_fig, output_name, i)
        )
        img.anchor = "A" + str(row_count + 1)
        ws.add_image(img)
        # increase row_count by height divided by default row height (20)
        row_count += round(h / 20) + 1

    return ws, row_count


def single_output_xlsx_df(obj, ws, row_count, formats=None, merges=None):
    """Save dataframe to excel

    Formats are specied in the following form:

    - {column_1: format, column_2: format}
    - for details about formatting see: https://openpyxl.readthedocs.io/en/stable/styles.html

    Moreover, conditional formatting is applied to column with evaluation ('EVALUATION')

    Args:
        obj (pd.DataFrame): dataframe to be saved
        ws (openpyxl object): excel worksheet object of openpyxl
        row_count (int): actual row count
        formats (dict, optional): formats of columns to be applied. Defaults to None.
        merges (dict, optional): information about merging of cells. Defaults to None.

    Returns:
        tuple: openpyxl worksheet: updated excel worksheet, updated row count (position of end of the table)
    """
    # pandas dataframe
    if isinstance(obj, pd.DataFrame):
        # deal with categorical variables
        cat_columns = list(obj.select_dtypes(["category"]).columns)
        for cat_col in cat_columns:
            obj[cat_col] = obj[cat_col].cat.categories[obj[cat_col].cat.codes]

        # write dataframe
        for r in dataframe_to_rows(obj, index=False, header=True):
            ws.append(r)
        # highlight header
        for cell in ws[row_count + 1]:
            cell.style = "Pandas"

        # conditional formation - evaluation of test
        eval_cols = [col for col in obj.columns if "EVALUATION" in col]
        for col in eval_cols:
            col_name = get_column_letter(obj.columns.get_loc(col) + 1)
            cell_range = "{}{}:{}{}".format(
                col_name, row_count + 2, col_name, row_count + len(obj.index) + 1
            )
            red_color, red_color_font = "ffc7ce", "9c0103"
            amber_color, amber_color_font = "ffdcc7", "9c4c01"
            green_color, green_color_font = "ceffc7", "039c01"

            red_font = styles.Font(size=14, bold=True, color=red_color_font)
            red_fill = styles.PatternFill(
                start_color=red_color, end_color=red_color, fill_type="solid"
            )
            amber_font = styles.Font(size=14, bold=True, color=amber_color_font)
            amber_fill = styles.PatternFill(
                start_color=amber_color, end_color=amber_color, fill_type="solid"
            )
            green_font = styles.Font(size=14, bold=True, color=green_color_font)
            green_fill = styles.PatternFill(
                start_color=green_color, end_color=green_color, fill_type="solid"
            )

            ws.conditional_formatting.add(
                cell_range,
                formatting.rule.CellIsRule(
                    operator="equal", formula=['"R"'], fill=red_fill, font=red_font
                ),
            )
            ws.conditional_formatting.add(
                cell_range,
                formatting.rule.CellIsRule(
                    operator="equal", formula=['"A"'], fill=amber_fill, font=amber_font
                ),
            )
            ws.conditional_formatting.add(
                cell_range,
                formatting.rule.CellIsRule(
                    operator="equal", formula=['"G"'], fill=green_fill, font=green_font
                ),
            )

        # formatting of columns
        if formats is not None:
            # loop over columns provided in formats
            for col in formats:
                if col in obj.columns:
                    col_name = get_column_letter(obj.columns.get_loc(col) + 1)
                    cell_range = "{}{}:{}{}".format(
                        col_name,
                        row_count + 2,
                        col_name,
                        row_count + len(obj.index) + 1,
                    )
                    # apply format
                    ws = format_cells(
                        ws=ws, cell_range=cell_range, cell_format=formats[col]
                    )

        if merges is not None:
            # loop over columns provided in merges
            for col in merges:
                if col in obj.columns:
                    # apply merges
                    ws = _merge_cells(ws=ws, obj=obj, col=col, row_count=row_count)

        # increase row_count
        row_count += len(obj.index) + 1

    return ws, row_count


def create_xlsx_sheet(
    wb,
    sheet_name,
    sheet_title,
    results_dict,
    output_folder_fig,
    formats_dict=None,
    merges_dict=None,
):
    """Create excel sheet

    Args:
        wb (openpyxl object): openpyxl workbook object
        sheet_name (str): name of sheet
        sheet_title (str): title of sheet
        results_dict (dict): dictionary with results objects to be saved
        output_folder_fig (str): path to folder where figures will be saved
        formats_dict (dict, optional): format specification. Defaults to None.
        merges_dict (dict, optional): information about merging of cells. Defaults to None.

    Returns:
        openpyxl workbook object
    """

    # function to save element
    def save_object(obj, ws, title, level, row_count):
        if obj is not None:
            # add title
            ws, row_count = add_title(
                text=title,
                level=level,
                position="A{}".format(row_count + 1),
                ws=ws,
                row_count=row_count,
            )

            try:
                if isinstance(obj, pd.DataFrame):
                    ws, row_count = single_output_xlsx_df(
                        obj=obj,
                        ws=ws,
                        row_count=row_count,
                        formats=formats_dict,
                        merges=merges_dict,
                    )
                elif isinstance(obj, plt.Figure):
                    ws, row_count = single_output_xlsx_fig(
                        obj=obj,
                        ws=ws,
                        row_count=row_count,
                        output_folder_fig=output_folder_fig,
                        output_name="fig_{}".format(title),
                    )
            except:
                print("Unable to save element")

        return ws, row_count

    # function to walk nested dictionary
    def walk_dict(d, ws, row_count, depth=0):
        if isinstance(d, dict):
            for k, v in d.items():
                if isinstance(v, dict):
                    # add title
                    ws, row_count = add_title(
                        text=str(k),
                        level=depth + 1,
                        position="A{}".format(row_count + 1),
                        ws=ws,
                        row_count=row_count,
                    )
                    ws, row_count = walk_dict(
                        d=v, ws=ws, row_count=row_count, depth=depth + 1
                    )
                else:
                    # try to save element
                    ws, row_count = save_object(
                        obj=v, ws=ws, title=k, level=depth + 2, row_count=row_count
                    )
        else:
            # try to save element
            ws, row_count = save_object(
                obj=d, ws=ws, title="", level=depth + 2, row_count=row_count
            )

        return ws, row_count

    # check length of sheet name
    if len(sheet_name) > 31:
        print("Warning: sheet name {} has more than 31 characters.".format(sheet_name))
        sheet_name = sheet_name[:31]

    # create sheet
    ws = wb.create_sheet(sheet_name)

    # sheet title
    ws, row_count = add_title(
        text=sheet_title, level=1, position="A1", ws=ws, row_count=0
    )

    # walk dictionary
    ws, row_count = walk_dict(d=results_dict, ws=ws, row_count=row_count)

    # adjust width
    ws = adjust_width(ws)

    return wb


def binning_result_output_pd_xlsx(results, output_folder, output_name="Binning"):
    """function saving binning results to excel

    Binning results are expected to be provided by function binning_result_output_pd.
    Outputs are generated to excel file.
    Moreover, plots are saved to subfolder ('Binning_plots'), that is expected to be created before calling this function.

    Args:
        results (dict): results provided by function binning_result_output_pd
        output_folder (str): output folder
        output_name (str, optional): name of output file. Defaults to 'Binning'.
    """
    ### Save output
    output_path = output_folder + "/" + output_name + ".xlsx"
    output_path_figures = output_folder + "/" + "Binning_plots"

    res_var = results["Details"]
    res_ov = results["Overview"]

    # create workbook
    wb = openpyxl.Workbook()

    # overview sheet
    wb = create_xlsx_sheet(
        wb=wb,
        sheet_name="OVERVIEW",
        sheet_title="OVERVIEW",
        results_dict=res_ov,
        output_folder_fig=output_path_figures,
        formats_dict={
            "Count": "# ##0",
            "Event": "# ##0",
            "Non-event": "# ##0",
            "Count (%)": "0.0%",
            "Event rate": "0.0%",
            "share_good": "0.0%",
            "share_bad": "0.0%",
            "SD": "0.0%",
            "WoE": "0.00",
            "SD_ABS": "0.0%",
        },
    )
    # loop over variables in results
    for key in res_var:
        ## create sheet
        wb = create_xlsx_sheet(
            wb=wb,
            sheet_name=key,
            sheet_title=key,
            results_dict=res_var[key],
            output_folder_fig=output_path_figures,
            formats_dict={
                "Count": "# ##0",
                "Event": "# ##0",
                "Non-event": "# ##0",
                "Count (%)": "0.0%",
                "Event rate": "0.0%",
                "share_good": "0.0%",
                "share_bad": "0.0%",
                "SD": "0.0%",
                "WoE": "0.00",
                "SD_ABS": "0.0%",
            },
        )

    # remove sheet: Sheet (added by default)
    wb.remove(wb["Sheet"])

    plt.close("all")
    # save excel output
    wb.save(output_path)


def save_output(
    df,
    output_type,
    output_name,
    output_folder,
    sheet_name="Sheet1",
    append_file=False,
    save_index=False,
):
    """This function saves dataframe to selected format

    Output can be save to .csv, .xlsx, or .pkl

    Output to csv:
    the existing file will be always overwritten

    Output to xlsx:
    the parameter append_file determines if existing file is overwritten:

    - True = existing file is not overwritten. However, if specified sheet exists it will be overwritten (other sheets will not be affected)
    - False = existing file is overwritten

    Args:
        df (pd.DataFrame): output to be saved (for 'PKL' any python type)
        output_type (str): output format ('XLSX','CSV','PKL')
        output_name (str): name of output file (only name, not path, without suffix), e.g. missing_values_overview
        output_folder (str): output folder path (without name of output_file)
        sheet_name (str): name of sheet (relevant only for output to excel)
        append_file (bool): should be output appended to existing file (relevant only for output to excel)

    """

    # save output according to specifications
    if output_type == "CSV":
        # construct output_path
        output_path = output_folder + "/" + output_name + ".csv"

        # save to csv
        try:
            df.to_csv(path_or_buf=output_path, sep=";")
        except:
            print(
                "Unable to save output: "
                + str(output_name)
                + ".csv"
                + " to folder:"
                + str(output_folder)
            )

    elif output_type == "XLSX":
        # construct output_path
        output_path = output_folder + "/" + output_name + ".xlsx"

        # make sure that sheet_name is str:
        sheet_name = str(sheet_name)
        # remove quatation marks from sheet name, also replace brackets
        sheet_name = (
            sheet_name.replace('"', "")
            .replace("'", "")
            .replace("[", "")
            .replace("]", "")
        )

        # check length of sheet name
        if len(sheet_name) > 31:
            print(
                "Warning: sheet name "
                + str(sheet_name)
                + " has more than 31 characters. (Saving file: "
                + str(output_name)
                + ".xlsx to "
                + str(output_folder)
                + ")"
            )
            sheet_name = sheet_name[:31]

        # function adjusting width of columns
        def columns_width(df, writer_book, sheet_name, save_index):
            # calculate widths of columns
            widths = df.apply(
                lambda x: round(
                    max(1.5 * len(str(x.name)), 1.25 * x.astype(str).map(len).max())
                ),
                axis=0,
            ).values
            # extract sheet
            sheet = writer_book[sheet_name]

            # shift of position of column (based on save_index)
            if save_index:
                pos_shift = 2
            else:
                pos_shift = 1

            for i, column_width in enumerate(widths):
                sheet.column_dimensions[
                    get_column_letter(i + pos_shift)
                ].width = column_width

            # return writer_book

        # simple save (one sheet, will overwrite whole file)
        def simple_save(df, output_path, sheet_name, save_index):
            # create excel output
            writer = pd.ExcelWriter(output_path, engine="openpyxl")

            df.to_excel(writer, sheet_name=sheet_name, index=save_index)

            # adjust column widths
            columns_width(
                df=df,
                writer_book=writer.book,
                sheet_name=sheet_name,
                save_index=save_index,
            )

            # save and close
            writer.close()

        try:
            # different approach acording to append option
            if append_file:
                # check if file exists
                if path.isfile(output_path):
                    # load file
                    # book = openpyxl.load_workbook(output_path)

                    writer = pd.ExcelWriter(output_path, engine="openpyxl", mode="a")
                    # writer.book = book

                    # remove sheet if exists
                    if sheet_name in writer.book.sheetnames:
                        writer.book.remove_sheet(writer.book[sheet_name])

                    df.to_excel(writer, sheet_name=sheet_name, index=save_index)
                    # adjust column widths
                    columns_width(
                        df=df,
                        writer_book=writer.book,
                        sheet_name=sheet_name,
                        save_index=save_index,
                    )

                    # save and close
                    writer.close()
                else:
                    # create excel output
                    simple_save(
                        df=df,
                        output_path=output_path,
                        sheet_name=sheet_name,
                        save_index=save_index,
                    )
            else:
                # create excel output

                simple_save(
                    df=df,
                    output_path=output_path,
                    sheet_name=sheet_name,
                    save_index=save_index,
                )

        except:
            print(
                "Unable to save output: "
                + str(output_name)
                + ".xlsx (Sheet: "
                + str(sheet_name)
                + ")"
                + " to folder: "
                + str(output_folder)
            )

    elif output_type == "PKL":
        # construct output_path
        output_path = output_folder + "/" + output_name + ".pkl"

        # save to pkl (pickle)
        # try:
        with open(output_path, "wb") as output:  # Overwrites any existing file.
            pickle.dump(df, output)
        # except:
        #     print('Unable to save output: ' + str(output_name) + '.pkl' + ' to folder:' + str(output_folder))

    else:
        print("Output format: " + str(output_type) + " is not supported")


def estimate_binning_opt_binning(
    input_sample,
    predictors,
    pred_info,
    binning_method,
    binning_settings=None,
    breaks_dict=None,
):
    """INITIALIZATION OF DICTIONARIES CONTAINING BINNING RESULTS"""
    bin_res = {}
    bin_obj = {}

    """FOR EVERY PREDICTOR"""
    for i in range(len(predictors)):
        # Preparing X and Y column  (nekonečna se nahradí nulama, probrat s Honzou co s tím, protože v tom případě nemáme žádné missing ani special
        # )
        pred = predictors[i]
        x = input_sample[pred]
        x = x.replace(np.inf, np.nan)
        x = x.replace(-np.inf, np.nan)
        x = x.fillna(0)
        target_col = "TARGET_12M"
        y = input_sample[target_col]

        # Perform binning, be it automatic or manual
        if binning_method == "AUTO":
            bn_obj = OptimalBinning(**binning_settings)
            bn_obj.fit(x, y)
        else:
            user_splits = breaks_dict[pred]
            user_splits_fixed = [True for key in user_splits]

            bn_obj = OptimalBinning(
                name=pred,
                user_splits=user_splits,
                user_splits_fixed=user_splits_fixed,
                monotonic_trend=None,
            )
            # solver='mip',
            try:
                bn_obj.fit(x, y)
            except Exception as e:
                print(
                    "Unable to produce binning for variable {} using split {}, {}".format(
                        pred, user_splits, e
                    )
                )
                bn_obj = OptimalBinning(name=pred)
                bn_obj.fit(x, y)

        ############################ #SOMERS'D#############################
        df_sd = input_sample[[target_col, pred]]
        df_sd.insert(
            0,
            pred + "_BN",
            bn_obj.transform(
                x, metric="woe", metric_special="empirical", metric_missing="empirical"
            ),
        )
        df_sd.insert(
            0,
            pred + "_BN_NAME",
            bn_obj.transform(
                x, metric="bins", metric_special="empirical", metric_missing="empirical"
            ),
        )
        sd = test_somers_d(
            input_sample=df_sd, x_column=target_col, y_column=pred + "_BN"
        ).loc[0, "SD"]
        ###################################################################

        ################## Insertion of woe column for the predictor if manual binning n#########################
        if binning_method == "MANUAL":
            binned_suffix = "_woe"
            woe_col = bn_obj.transform(
                input_sample[pred],
                metric="woe",
                metric_special="empirical",
                metric_missing="empirical",
            )
            input_sample.insert(
                len(input_sample.columns), pred + binned_suffix, woe_col
            )

        bin_res_df = bn_obj.binning_table.build()  # no teoreticky se může pracovat nějak už s tímhle jako reporty a nezesložiťovat ten kód
        # domluva s honzou

        """THIS ALL JUST ADDS SD THERE TO ALL ROWS"""  # co s tou výstupní tabulkou?
        bin_res_df = bin_res_df.loc[
            bin_res_df.index != "Totals",
            ["Bin", "WoE"],
        ]
        # add columns about results on sample
        bin_res_df = bin_res_df.merge(
            df_sd.groupby(pred + "_BN_NAME").apply(lambda x: bin_ov_helper(x)),
            how="left",
            left_on="Bin",
            right_index=True,
        )
        bin_res_df.fillna(0, inplace=True)
        bin_res_df["Count (%)"] = (
            bin_res_df["Count (%)"] / bin_res_df["Count (%)"].sum()
        )
        totals_row = pd.Series(
            {
                "Bin": "",
                "WoE": "",
                "Count": bin_res_df["Count"].sum(),
                "Count (%)": bin_res_df["Count (%)"].sum(),
                "Non-event": bin_res_df["Non-event"].sum(),
                "Event": bin_res_df["Event"].sum(),
                "Event rate": bin_res_df["Event"].sum() / bin_res_df["Count"].sum(),
            },
            name="Totals",
        )
        bin_res_df = pd.concat(
            [bin_res_df, pd.DataFrame(totals_row).T], ignore_index=False
        )
        # number of non-special bins
        # n_non_spec_bins = sum(
        #     ~bin_res_df['Bin'].isin(['Missing','Special','']))

        # add somers D
        bin_res_df["SD"] = sd

        # monotonicity of bins
        # target relevant - exclude special bins
        target_rel = bin_res_df.loc[
            ~bin_res_df["Bin"].isin(["Missing", "Special", ""]),
            "Event rate",
        ]
        if target_rel.is_monotonic_increasing:
            monotonic = "INCREASING"
        elif target_rel.is_monotonic_decreasing:
            monotonic = "DECREASING"
        else:
            monotonic = "NOT_MONOTON"

        """PREPARING FOR PLOTTING"""
        var_info = pred_info.loc[pred_info["Code"] == pred, :]
        print(var_info)
        var_info_pred = var_info.loc[:, ["Code", "Factor"]].T.reset_index()
        var_info_pred.columns = ["CATEGORY", "VALUE"]
        var_info_pred = pd.concat(
            [
                var_info_pred,
                pd.DataFrame([{"CATEGORY": "SD", "VALUE": sd}]),
            ],
            ignore_index=True,
        )
        var_info_pred = pd.concat(
            [
                var_info_pred,
                pd.DataFrame([{"CATEGORY": "MONOTONIC", "VALUE": monotonic}]),
            ],
            ignore_index=True,
        )

        title_name = "{} - {}".format(
            var_info_pred.loc[var_info_pred["CATEGORY"] == "Code", "VALUE"].values[0],
            var_info_pred.loc[var_info_pred["CATEGORY"] == "Factor", "VALUE"].values[0],
        )

        """PLOTTING WOE"""  # dáme tam ploty nebo ne? hodně zjednoduší kod, když tam nebudou
        # woe_fig = woe_bin_plot(bin_res=bin_res_df, title=title_name)

        """PUT IT ALL INTO DICTIONARY"""
        bin_res[pred] = {
            "Overview": bin_res_df,
            "Binning object": bn_obj,
            "Variable information": var_info_pred,
            # config.bn_results_woe_plot: woe_fig,
        }
        # key_arr.append(bin_res_df)

        bin_obj[pred] = {
            "binning_method": binning_method,
            "binning_object": bn_obj,
            "merge_buckets": False,
            "merge_buckets": None,
            "replacement_info": None,
            "Binning quadrants": None,
            "var_info": var_info,
        }

    if binning_method == "MANUAL":
        return input_sample, bin_res, bin_obj
    else:
        return input_sample, bin_res, bin_obj


def test_pairwise_correlation(
    input_sample, variables, corr_method="spearman", output_type="long"
):
    """Test: pairwise correlation

    Correlation between all pairs specified in variables argument is calculated using selected method (corr_method).

    Pandas method .corr is considered for calculation of correlation.

    Argument output_types specifies form of the returned object:

    - 'long' - correlation table in long format, each row corresponds to one pair of variables
    - otherwise dictionary containing same table as for option 'long' and coreelation matrix is returned

    Args:
        input_sample (pd.DataFrame): considered sample
        variables (list): list of variables for which correlation is calculated
        corr_method (str, optional): method for correlation calculation ('spearman', 'pearson' or 'kendall'). Defaults to 'spearman'.
        output_type (str, optional): type of output to be returned by this function. Defaults to 'long'.

    Returns:
        pd.DataFrame: correlation matrix converted to long format (see details below)
    """
    """​Test: pairwise correlation

    Correlation between all pairs specified in variables argument is calculated using selected method (corr_method).

    Pandas method .corr is considered for calculation of correlation.

    The following output is produced
    - corr_long: correlation matrix converted to long format (which is more suitable for the following steps in workflow)
                table contains only one triangle of corr_m without diagonal.
                corr_long contains the following columns (names are defined by config):
                - 'Code_X': variable X
                - 'Code_Y': variable Y
                - config.mv_corr_var_id: identificator of pair (X---Y)
                - 'CORR': correlation coefficient

    Args:​
        input_sample (dataframe): considered sample
        variables (list): list of variables for which correlation is calculated
        corr_method: method for correlation calculation ('spearman', 'pearson' or 'kendall')

    Returns:​
        dataframe: correlation matrix converted to long format (see details below)

    """
    if len(variables) >= 2:
        # subset only relevant variables
        input_sample = input_sample[variables]

        ## calculate pairwise correlation (according to selected method)
        if corr_method == "spearman":
            corr_m = input_sample.corr(method="spearman")
        elif corr_method == "pearson":
            corr_m = input_sample.corr(method="pearson")
        elif corr_method == "kendall":
            corr_m = input_sample.corr(method="kendall")

        ## convert correlation matrix to 'long' table
        corr_m = corr_m.rename_axis("Code_X").reset_index()
        corr_long = pd.melt(
            corr_m,
            id_vars="Code_X",
            var_name="Code_Y",
            value_name="CORR",
        )

        # remove unwanted rows (i.e. rows with same variable and one of duplicate - different order of variables)
        corr_long["Code"] = np.where(
            corr_long["Code_X"] > corr_long["Code_Y"],
            corr_long["Code_X"] + "---" + corr_long["Code_Y"],
            corr_long["Code_Y"] + "---" + corr_long["Code_X"],
        )
        # remove cases with same x and y
        corr_long = corr_long.loc[
            corr_long["Code_X"] != corr_long["Code_Y"],
            ["Code", "CORR"],
        ]
        # remove duplicate rows
        corr_long = corr_long.drop_duplicates()
        # add absolute value of correlation
        corr_long["CORR_ABS"] = corr_long["CORR"].abs()
        # create again X and Y variable
        corr_long[["Code_X", "Code_Y"]] = corr_long["Code"].str.split(
            "---", expand=True
        )
        # order by absolute value of correlation
        corr_long.sort_values(by="CORR_ABS", ascending=False, inplace=True)
    else:
        corr_long = None

    # overall level - maximal p-value
    corr_long = pd.concat(
        [
            corr_long,
            pd.DataFrame(
                [
                    {
                        "Code": "Overall",
                        "CORR_ABS": corr_long["CORR_ABS"].max(),
                    }
                ]
            ),
        ],
        ignore_index=True,
    )

    if output_type == "long":
        return corr_long
    else:
        return {
            "Correlation table": corr_long,
            "Correlation matrix": corr_m,
        }


def pairwise_correlation_runner(
    input_sample,
    variables,
    corr_method,
    output_folder,
    master_table=None,
    use_segments=False,
    segments=None,
):
    """Runner for pairwise correlation calculation

    Args:
        input_sample (pd.DataFrame): considered sample
        variables (list): list of variables to be considered for correlation analysis
        corr_method (str): correlation method to be considered
        output_folder (str): folder to save results
        master_table (pd.DataFrame, optional): master tabkle with information about variables. Defaults to None.
        use_segments (bool, optional): whether to perfrom analysis on segments. Defaults to False.
        segments ([type], optional): columns that identify segments on which analysis shall be performed. Defaults to None.

    Returns:
        pd.DataFrame: overview of correlation (long format)
    """
    # check if correlation method is supported (if not use default value - spearman)
    if corr_method not in ["spearman", "pearson", "kendall"]:
        print(
            "Selected correlation method: "
            + corr_method
            + " is not supported. The method: "
            + "spearman"
            + " will be considered instead."
        )
        corr_method = "spearman"

    # calculate correlation at overall level
    corr_res = test_pairwise_correlation(
        input_sample=input_sample,
        variables=variables,
        corr_method=corr_method,
        output_type="all",
    )

    # correlation clusters
    corr_res_clusters = identify_correlated_clusters(
        corr_long=corr_res["Correlation table"],
        corr_m=corr_res["Correlation matrix"],
    )

    # loop over segments if selected
    if use_segments:
        for segment in segments:
            # we need only second element (both elements can be extracted if function returns pd.Series, this would require a transformation of output)
            corr_long_segment = (
                input_sample.groupby(segment)
                .apply(
                    lambda row: test_pairwise_correlation(
                        input_sample=row, variables=variables, corr_method=corr_method
                    )
                )
                .reset_index()
            )
            # to wide format
            corr_long_segment = corr_long_segment.pivot(
                index=["Code", "Code_X", "Code_Y"],
                columns=segment,
                values="CORR",
            )

            corr_long_segment = corr_long_segment.loc[
                corr_long_segment["Code"] != "Overall",
                :,
            ]
    else:
        corr_long_segments = None

    # save output
    wb = openpyxl.Workbook()

    # overview sheeet
    wb = create_xlsx_sheet(
        wb=wb,
        sheet_name="OVERVIEW",
        sheet_title="Overview",
        results_dict=corr_res,
        output_folder_fig=output_folder,
        formats_dict={
            "CORR": "0.0%",
            "CORR_ABS": "0.0%",
        },
    )
    # clusters
    wb = create_xlsx_sheet(
        wb=wb,
        sheet_name="CLUSTERS",
        sheet_title="Clusters",
        results_dict=corr_res_clusters,
        output_folder_fig=output_folder,
        formats_dict={
            "CORR": "0.0%",
            "CORR_ABS": "0.0%",
        },
    )
    # segments
    if corr_long_segments is not None:
        wb = create_xlsx_sheet(
            wb=wb,
            sheet_name="SEGMENTS",
            sheet_title="Segments",
            results_dict=corr_long_segments,
            output_folder_fig=output_folder,
            formats_dict={
                "CORR": "0.0%",
                "CORR_ABS": "0.0%",
            },
        )

    # remove sheet: Sheet (added by default)
    wb.remove(wb["Sheet"])

    # save excel output
    wb.save("{}/correlation_overview.xlsx".format(output_folder))

    return corr_res["Correlation table"]


def identify_correlated_clusters(corr_long, corr_m, th_corr=0.7, method="list"):
    """Identify clusters of correlated variables

    Args:
        corr_long (pd.DataFrame): correlation results in long format
        corr_m (pd.DataFrame): correlation matrix
        th_corr (float, optional): threshold for correlation. Defaults to 0.7.
        method (str, optional): method for identification (currently only one option). Defaults to 'list'.

    Returns:
        dict: results with identified clusters
    """

    def find_correlated_with(var_list):
        if isinstance(var_list, str):
            var_list = [var_list]

        while True:
            changed = False
            var_list_prev = var_list.copy()  # save previous list

            # perform one iteration
            var_list = corr_long.loc[
                (corr_long["Code_X"].isin(var_list))
                | (corr_long["Code_Y"].isin(var_list)),
                ["Code_X", "Code_Y"],
            ]

            var_list = list(set(list(var_list["Code_X"]) + list(var_list["Code_Y"])))

            # check if model changed
            if set(var_list) != set(var_list_prev):
                changed = True

            if not changed:
                break

        return var_list

    def subset_corr_matrix(corr_matrix, cols, rows):
        cols_to_keep = ["Code_X", "COL_LABEL", "GROUP"]
        cols_to_keep = [key for key in cols_to_keep if key in corr_matrix.columns]

        cols = list(cols)
        cols = cols_to_keep + cols

        corr_matrix = corr_matrix.loc[corr_matrix["Code_X"].isin(rows), cols]

        # sort rows and columns
        corr_matrix.sort_index(axis=0, inplace=True)
        corr_matrix.sort_index(axis=1, inplace=True)

        return corr_matrix

    if method == "list":
        # select pairs with abs. corr above threshold
        corr_long = corr_long.loc[
            (corr_long["CORR_ABS"] >= th_corr) & (corr_long["Code"] != "Overall"),
            :,
        ]
        res_clustr = {}

        selected = []
        var_x = set(corr_long["Code_X"])
        var_y = set(corr_long["Code_Y"])
        not_selected = list(var_x) + list(var_y - var_x)

        # overview of variables
        res_clustr_vars = pd.DataFrame(columns=["Code", "CLUSTER"])

        n_clusters = 0

        while len(not_selected) > 0:
            n_clusters += 1

            # select variable
            var_list = not_selected[0]

            var_list = find_correlated_with(var_list=var_list)

            # create cluster
            res_clustr["Cluster {}".format(n_clusters)] = {
                "Cluster variables": var_list,
                "Correlation matrix": subset_corr_matrix(
                    corr_matrix=corr_m, cols=var_list, rows=var_list
                ),
            }

            # update selected, not selected
            selected = selected + var_list
            not_selected = [key for key in not_selected if key not in selected]

            # update list of variables
            res_clustr_vars = pd.concat(
                [
                    res_clustr_vars,
                    pd.DataFrame(
                        {
                            "Code": var_list,
                            "CLUSTER": "Cluster {}".format(n_clusters),
                        }
                    ),
                ]
            )

        # final results
        corr_m_cl = subset_corr_matrix(
            corr_matrix=corr_m,
            cols=res_clustr_vars["Code"],
            rows=res_clustr_vars["Code"],
        )
        corr_m_cl = res_clustr_vars.merge(
            corr_m_cl,
            how="right",
            right_on="Code_X",
            left_on="Code",
        )
        corr_m_cl.sort_values(by="CLUSTER", inplace=True)

        res_clustr = {
            "Overview": {
                "Cluster variables": res_clustr_vars,
                "Correlation matrix": corr_m_cl,
            },
            "Details": res_clustr,
        }

    return res_clustr


def estimate_binning_opt_binning(
    input_sample,
    predictors,
    pred_info,
    binning_method,
    binning_settings=None,
    breaks_dict=None,
):
    """INITIALIZATION OF DICTIONARIES CONTAINING BINNING RESULTS"""
    bin_res = {}
    bin_obj = {}

    """FOR EVERY PREDICTOR"""
    for i in range(len(predictors)):
        # Preparing X and Y column  (nekonečna se nahradí nulama, probrat s Honzou co s tím, protože v tom případě nemáme žádné missing ani special
        # )
        pred = predictors[i]
        x = input_sample[pred]
        x = x.replace(np.inf, np.nan)
        x = x.replace(-np.inf, np.nan)
        x = x.fillna(0)
        target_col = "TARGET_12M"
        y = input_sample[target_col]

        # Perform binning, be it automatic or manual
        if binning_method == "AUTO":
            bn_obj = OptimalBinning(**binning_settings)
            bn_obj.fit(x, y)
        else:
            user_splits = breaks_dict[pred]
            user_splits_fixed = [True for key in user_splits]

            bn_obj = OptimalBinning(
                name=pred,
                user_splits=user_splits,
                user_splits_fixed=user_splits_fixed,
                monotonic_trend=None,
                solver="mip",
            )

            try:
                bn_obj.fit(x, y)
            except Exception as e:
                print(
                    "Unable to produce binning for variable {} using split {}, {}".format(
                        pred, user_splits, e
                    )
                )
                bn_obj = OptimalBinning(name=pred)
                bn_obj.fit(x, y)
        ############################ #SOMERS'D#############################
        df_sd = input_sample[[target_col, pred]]
        df_sd.insert(
            0,
            pred + "_BN",
            bn_obj.transform(
                x, metric="woe", metric_special="empirical", metric_missing="empirical"
            ),
        )
        df_sd.insert(
            0,
            pred + "_BN_NAME",
            bn_obj.transform(
                x, metric="bins", metric_special="empirical", metric_missing="empirical"
            ),
        )
        sd = test_somers_d(
            input_sample=df_sd, x_column=target_col, y_column=pred + "_BN"
        ).loc[0, "SD"]
        ###################################################################

        ################## Insertion of woe column for the predictor if manual binning n#########################
        if binning_method == "MANUAL":
            binned_suffix = "_woe"
            woe_col = bn_obj.transform(
                input_sample[pred],
                metric="woe",
                metric_special="empirical",
                metric_missing="empirical",
            )
            input_sample.insert(
                len(input_sample.columns), pred + binned_suffix, woe_col
            )

        bin_res_df = bn_obj.binning_table.build()  # no teoreticky se může pracovat nějak už s tímhle jako reporty a nezesložiťovat ten kód
        # domluva s honzou

        """THIS ALL JUST ADDS SD THERE TO ALL ROWS"""  # co s tou výstupní tabulkou?
        bin_res_df = bin_res_df.loc[
            bin_res_df.index != "Totals",
            ["Bin", "WoE"],
        ]
        # add columns about results on sample
        bin_res_df = bin_res_df.merge(
            df_sd.groupby(pred + "_BN_NAME").apply(lambda x: bin_ov_helper(x)),
            how="left",
            left_on="Bin",
            right_index=True,
        )
        bin_res_df.fillna(0, inplace=True)
        bin_res_df["Count (%)"] = (
            bin_res_df["Count (%)"] / bin_res_df["Count (%)"].sum()
        )
        totals_row = pd.Series(
            {
                "Bin": "",
                "WoE": "",
                "Count": bin_res_df["Count"].sum(),
                "Count (%)": bin_res_df["Count (%)"].sum(),
                "Non-event": bin_res_df["Non-event"].sum(),
                "Event": bin_res_df["Event"].sum(),
                "Event rate": bin_res_df["Event"].sum() / bin_res_df["Count"].sum(),
            },
            name="Totals",
        )
        bin_res_df = pd.concat(
            [bin_res_df, pd.DataFrame(totals_row).T], ignore_index=False
        )
        # number of non-special bins
        # n_non_spec_bins = sum(
        #     ~bin_res_df['Bin'].isin(['Missing','Special','']))

        # add somers D
        bin_res_df["SD"] = sd

        # monotonicity of bins
        # target relevant - exclude special bins
        target_rel = bin_res_df.loc[
            ~bin_res_df["Bin"].isin(["Missing", "Special", ""]),
            "Event rate",
        ]
        if target_rel.is_monotonic_increasing:
            monotonic = "INCREASING"
        elif target_rel.is_monotonic_decreasing:
            monotonic = "DECREASING"
        else:
            monotonic = "NOT_MONOTON"

        """PREPARING FOR PLOTTING"""
        var_info = pred_info.loc[pred_info["Code"] == pred, :]
        print(var_info)
        var_info_pred = var_info.loc[:, ["Code", "Factor"]].T.reset_index()
        var_info_pred.columns = ["CATEGORY", "VALUE"]
        var_info_pred = pd.concat(
            [
                var_info_pred,
                pd.DataFrame([{"CATEGORY": "SD", "VALUE": sd}]),
            ],
            ignore_index=True,
        )
        var_info_pred = pd.concat(
            [
                var_info_pred,
                pd.DataFrame([{"CATEGORY": "MONOTONIC", "VALUE": monotonic}]),
            ],
            ignore_index=True,
        )

        title_name = "{} - {}".format(
            var_info_pred.loc[var_info_pred["CATEGORY"] == "Code", "VALUE"].values[0],
            var_info_pred.loc[var_info_pred["CATEGORY"] == "Factor", "VALUE"].values[0],
        )

        """PLOTTING WOE"""  # dáme tam ploty nebo ne? hodně zjednoduší kod, když tam nebudou
        # woe_fig = woe_bin_plot(bin_res=bin_res_df, title=title_name)

        """PUT IT ALL INTO DICTIONARY"""
        bin_res[pred] = {
            "Overview": bin_res_df,
            "Binning object": bn_obj,
            "Variable information": var_info_pred,
            # config.bn_results_woe_plot: woe_fig,
        }
        # key_arr.append(bin_res_df)

        bin_obj[pred] = {
            "binning_method": binning_method,
            "binning_object": bn_obj,
            "merge_buckets": False,
            "merge_buckets": None,
            "replacement_info": None,
            "Binning quadrants": None,
            "var_info": var_info,
        }

    if binning_method == "MANUAL":
        return input_sample, bin_res, bin_obj
    else:
        return input_sample, bin_res, bin_obj


def stepwise_selection(data, response, candidate_vars, max_vars=None, verbose=True):
    """
    Stepwise selection based on AIC for logistic regression (Logit).

    Parameters
    ----------
    data : pandas.Dataframe
        Dataset containing both the target and candidate predictors.
    response : str
        Name of the target variable (e.g., "TARGET_12M").
    candidate_vars : list
        List of candidate predictors to be considered for selection.
    max_vars : int or None
        Optional limit on how many variables the model can include.
    verbose : bool
        If True, prints progress updates for each iteration.
    """

    # Start with an empty model
    selected = []

    # All candidate variables that are not yet selected
    remaining = list(candidate_vars)

    # Dependent variable
    y = data[response]

    # Initial AIC (set to infinity so anything will be an improvement)
    current_aic = np.inf

    # Flag indicating if something changed in the last iteration
    changed = True

    # Main loop – runs until the model stops improving
    while changed:
        changed = False

        # FORWARD STEP
        # Try adding each remaining variable and see which gives the best (lowest) AIC
        best_aic_forward = np.inf
        best_var_forward = None

        for var in remaining:
            # Build model with currently selected + one new variable
            vars_to_try = selected + [var]
            X = sm.add_constant(data[vars_to_try])

            try:
                model = sm.Logit(y, X).fit(disp=0)
                aic = model.aic
            except Exception:
                # Skip this variable if the model fails to converge or is ill-conditioned
                continue

            # Keep track of the variable that gives the lowest AIC
            if aic < best_aic_forward:
                best_aic_forward = aic
                best_var_forward = var

        # If adding a new variable improves AIC at least by 1 percent, keep it
        if best_var_forward is not None and best_aic_forward < current_aic * (0.99):
            selected.append(best_var_forward)
            remaining.remove(best_var_forward)
            current_aic = best_aic_forward
            changed = True
            if verbose:
                print(f"[FORWARD] added {best_var_forward}, AIC = {current_aic:.3f}")

        # Stop if we already reached the variable limit
        if max_vars is not None and len(selected) >= max_vars:
            break

        # BACKWARD STEP
        # Try removing variables one by one to see if AIC improves
        if len(selected) > 1:
            best_aic_backward = current_aic
            worst_var = None

            for var in list(selected):
                # Build model without this variable
                vars_to_try = [v for v in selected if v != var]
                X = sm.add_constant(data[vars_to_try])

                try:
                    model = sm.Logit(y, X).fit(disp=0)
                    aic = model.aic
                except Exception:
                    # Skip if model fails to converge
                    continue

                # Check if removing this variable improves AIC
                if aic < best_aic_backward:
                    best_aic_backward = aic
                    worst_var = var

            # If removing a variable improves AIC at least by 1%, drop it
            if worst_var is not None and best_aic_backward < current_aic * (0.99):
                selected.remove(worst_var)
                remaining.append(worst_var)
                current_aic = best_aic_backward
                changed = True
                if verbose:
                    print(f"[BACKWARD] dropped {worst_var}, AIC = {current_aic:.3f}")

    # Print the final results
    if len(selected) > 0:
        X_final = sm.add_constant(data[selected]).rename(columns={"const": "intercept"})
        final_model = sm.Logit(y, X_final).fit(disp=0)
        if verbose:
            print("Final list of variables:", selected)
            print(f"Final AIC: {final_model.aic:.3f}")
        return final_model
    else:
        if verbose:
            print("No variables were selected.")
        return None


def backward_elimination_pvalue(data, response, initial_vars, alpha=0.05, verbose=True):
    """
    Backward elimination based on p-values for a Logit model.

    Parameters
    ----------
    data : pandas.DataFrame
        Dataset containing both the target and predictors.
    response : str
        Name of the target variable (e.g., "TARGET_12M").
    initial_vars : list
        Starting list of variables to include in the model.
        The function will try to remove non-significant ones.
    alpha : float
        Significance level threshold. Variables with p-value > alpha
        are considered non-significant and candidates for removal.
    verbose : bool
        If True, prints information about each elimination step.
    """

    # Copy the initial list so we don't modify the original
    remaining = list(initial_vars)

    # Target vector
    y = data[response]

    # Main loop: keep refitting and dropping variables
    while True:
        # safety check: if remaining becomes empty
        if len(remaining) == 0:
            if verbose:
                print("\nAll variables have been dropped. No predictors remain.")
            return None

        # Fit the current model with the remaining variables
        X = sm.add_constant(data[remaining])
        X = X.rename(columns={"const": "intercept"})
        model = sm.Logit(y, X).fit(disp=0)

        # Get p-values and drop the intercept from consideration
        pvals = model.pvalues.drop("intercept", errors="ignore")

        # Find the largest p-value and the corresponding variable
        max_pval = pvals.max()
        worst_var = pvals.idxmax()

        if max_pval <= alpha:
            if verbose:
                print(
                    "\nAll remaining variables are significant (p <= {:.2f}).".format(
                        alpha
                    )
                )
                print("Final list of variables:", remaining)
                print(f"Final AIC: {model.aic:.3f}")
            return model

        # Otherwise, show and drop the worst one
        if verbose:
            print("\nCurrent model with variables:", remaining)
            print("Max p-value:", max_pval, "->", worst_var)
            print(f"Dropping variable {worst_var} (p = {max_pval:.4f})")

        remaining.remove(worst_var)


#  SOMERS'D BY YEARS
def _somers_sd(df, target_col):
    return test_somers_d(df, x_column=target_col, y_column=f"{target_col}_pred").loc[
        0, "SD"
    ]


def _by_year_stats(df, target_col, year_col="YEAR"):
    g = df.groupby(year_col, dropna=False, observed=True)
    try:
        sd = g.apply(lambda d: _somers_sd(d, target_col), include_groups=False)
    except TypeError:
        sd = g.apply(lambda d: _somers_sd(d, target_col))
    out = pd.concat(
        [sd.rename("SD"), g.size().rename("N"), g[target_col].sum().rename("Defaults")],
        axis=1,
    ).reset_index()
    out["N"] = out["N"].astype(int)
    out["Defaults"] = out["Defaults"].astype(int)
    return out


def _overall_stats(df, target_col):
    return pd.DataFrame(
        {
            "SD_overall": [_somers_sd(df, target_col)],
            "N_overall": [int(len(df))],
            "Defaults_overall": [int(df[target_col].sum())],
        }
    )


def plot_roc(df, y, yhat, label=""):
    fpr, tpr, _ = roc_curve(df[y], df[yhat])
    auc = roc_auc_score(df[y], df[yhat])
    ks = (tpr - fpr).max()
    import matplotlib.pyplot as plt

    plt.figure(figsize=(5, 4))
    plt.plot(fpr, tpr, label=f"{label} AUC={auc:.3f}, KS={ks:.3f}")
    plt.plot([0, 1], [0, 1], "--", color="gray")
    plt.xlabel("FPR")
    plt.ylabel("TPR")
    plt.legend()
    plt.tight_layout()
    plt.show()
    return auc, ks


def plot_score_hist_with_dr(
    df,
    score_col="SCORE",
    target_col="TARGET_12M",
    bin_edges=None,
    bin_width=20,
    title="Score distribution with DR",
):
    """
    Plot score histogram with per-bin default rate overlaid.

    Parameters
    ----------
    df : pd.DataFrame
        Data containing score and binary target.
    score_col : str
        Column name with the score.
    target_col : str
        Column name with the default flag (0/1).
    bin_edges : array-like or None
        If given, use these exact bin edges for both histogram and DR calc.
    bin_width : int
        If bin_edges is None, create edges with this fixed width.
    """
    d = df[[score_col, target_col]].dropna()
    scores = d[score_col].to_numpy()

    # Build bin edges if not provided (align to nice multiples of bin_width)
    if bin_edges is None:
        s_min = np.floor(scores.min() / bin_width) * bin_width
        s_max = np.ceil(scores.max() / bin_width) * bin_width
        bin_edges = np.arange(s_min, s_max + bin_width, bin_width)

    # Compute DR per bin using the SAME edges
    bins = pd.cut(d[score_col], bin_edges, include_lowest=True, right=False)
    dr_by_bin = d.groupby(bins, observed=True)[target_col].mean()

    # For plotting DR at bin centers
    centers = (bin_edges[:-1] + bin_edges[1:]) / 2
    # Align DR to edges order
    # (groupby(Categorical) returns index matching the interval order)
    dr_vals = dr_by_bin.to_numpy()

    # Plot
    fig, ax1 = plt.subplots(figsize=(10, 4))
    ax1.hist(scores, bins=bin_edges, edgecolor="black", alpha=0.8, label="Count")
    ax1.set_xlabel("Score")
    ax1.set_ylabel("Count")
    ax1.set_title(title)

    # Secondary axis for DR
    ax2 = ax1.twinx()
    ax2.plot(centers, dr_vals, marker="o", linestyle="--", label="DR per bin")
    ax2.set_ylabel("Default rate")
    ax2.yaxis.set_major_formatter(PercentFormatter(xmax=1.0))

    # Combined legend
    l1, lab1 = ax1.get_legend_handles_labels()
    l2, lab2 = ax2.get_legend_handles_labels()
    ax1.legend(l1 + l2, lab1 + lab2, loc="upper right")

    plt.tight_layout()
    plt.show()


def simple_resample(input_sample: pd.DataFrame, n: int):
    """
    Draw a bootstrap sample (with replacement) of size `n` from `input_sample`.

    Parameters
    ----------
    input_sample : pd.DataFrame
        Original data.
    n : int
        Number of rows to draw (usually len(input_sample)).

    Returns
    -------
    pd.DataFrame
        Bootstrap resample of the data.
    """
    return resample(input_sample, n_samples=n, replace=True)


def regression_coeff(
    sample: pd.DataFrame,
    predictors: list[str],
    target_col: str,
):
    """
    Fit a logistic regression on one sample and return p-values + Somers' D.

    Parameters
    ----------
    sample : pd.DataFrame
        Data (one bootstrap resample or the original sample).
    predictors : list of str
        Names of the predictor columns used in the regression.
    target_col : str
        Name of the binary target column (0/1).

    Returns
    -------
    np.ndarray
        1D array containing:
        [pvalue_const, pvalue_pred1, ..., pvalue_predK, somers_D]
        i.e. all model p-values (including intercept) followed by Somers' D.
    """
    # X and y for statsmodels (add constant for intercept)
    X = sm.add_constant(sample[predictors])
    y = sample[target_col]

    # estimate logistic regression
    logit_mod = sm.Logit(endog=y, exog=X)
    estimated_model = logit_mod.fit(disp=0)

    # predicted probabilities
    sample = sample.copy()
    sample[f"{target_col}_pred"] = estimated_model.predict(X)

    # Somers' D between target and predicted score
    sd = test_somers_d(
        input_sample=sample,
        x_column=target_col,
        y_column=f"{target_col}_pred",
    ).loc[0, "SD"]

    # concatenate p-values and Somers' D into one array
    return np.append(estimated_model.pvalues.to_numpy(), sd)


def bootstrap(
    input_sample: pd.DataFrame,
    predictors: list[str],
    target_col: str,
    sample_method=simple_resample,
    n_samples: int = 1000,
):
    """
    Run a bootstrap of the logistic regression and Somers' D.

    For each bootstrap iteration:
      1. Draw a resample of size n (with replacement) from `input_sample`
         using `sample_method`.
      2. Fit the logistic regression and compute:
         - p-values of all coefficients
         - Somers' D for predicted probabilities.
      3. Store the results.

    Parameters
    ----------
    input_sample : pd.DataFrame
        Original dataset.
    predictors : list of str
        Predictor column names.
    target_col : str
        Binary target column name.
    sample_method : callable, optional
        Function that takes (input_sample, n) and returns a bootstrap sample.
        Default is `simple_resample`.
    n_samples : int, optional
        Number of bootstrap replications. Default is 1000.

    Returns
    -------
    np.ndarray
        2D array of shape (n_samples, k+1), where k is the number of
        model parameters (including intercept) and the last column is Somers' D.
    """
    n = len(input_sample)
    estimates = []

    for _ in range(n_samples):
        boot_sample = sample_method(input_sample, n)
        est = regression_coeff(boot_sample, predictors, target_col)
        estimates.append(est)

    return np.vstack(estimates)


def default_dist_plot(
    df: pd.DataFrame,
    *,
    score_col: str = "final_score",
    default_col: str = "TARGET_12M",
    n_bins: int = 15,
    quantile_bins: bool = True,
    top_n: int | None = None,  # keep only the first N LOWEST scores
):
    """
    Plot the relationship between score distribution and default behaviour.

    This function:
      1. Sorts observations from **low → high score** (low = better risk).
      2. (Optionally) keeps only the lowest `top_n` scores (useful for PD curves).
      3. Splits the data into score bins using either:
         - quantile-based bins (`pd.qcut`), or
         - equal-width bins (`pd.cut`).
      4. Computes, for each bin:
            - number of observations,
            - number of defaults,
            - number of non-defaults,
            - default rate (DR).
      5. Produces a bar chart showing counts of defaults + non-defaults,
         overlaid with a line showing the default rate per bin.

    Parameters
    ----------
    df : pd.DataFrame
        Input dataset containing a score column and a binary default indicator.
    score_col : str, default "final_score"
        Name of the numeric score column. Lower score = better risk.
    default_col : str, default "TARGET_12M"
        Name of the binary default indicator column (0/1).
    n_bins : int, default 15
        Number of bins to divide the score distribution into.
    quantile_bins : bool, default True
        If True, create bins with equal number of observations (quantiles).
        If False, create fixed-width score intervals.
    top_n : int or None, default None
        If provided, only the lowest `top_n` scores are used for plotting.

    Returns
    -------
    pd.DataFrame
        A table with one row per bin containing:
            - bin (score interval),
            - Defaults,
            - NonDefaults,
            - Observations,
            - DR (default rate).

    Notes
    -----
    - The x-axis shows the **bin centers**, not the raw intervals.
    - The bar heights show counts (defaults + non-defaults).
    - The line shows the default rate across bins.
    - The plot always follows the direction **low → high risk score**.
    """
    data = df[[score_col, default_col]].dropna().copy()
    data[default_col] = data[default_col].astype(int)

    # keep lowest scores first (lower is better)
    data = data.sort_values(score_col, ascending=True)
    if top_n is not None:
        data = data.head(top_n)

    # binning: left→right is low→high
    if quantile_bins:
        data["bin"], _edges = pd.qcut(
            data[score_col], q=n_bins, retbins=True, duplicates="drop"
        )
    else:
        data["bin"], _edges = pd.cut(
            data[score_col], bins=n_bins, retbins=True, include_lowest=True
        )

    # ensure category order is low→high (left→right)
    ordered = sorted(data["bin"].cat.categories)  # low to high
    data["bin"] = data["bin"].cat.reorder_categories(ordered, ordered=True)

    # aggregate
    g = data.groupby("bin")[default_col].agg(Defaults="sum", Observations="count")
    g["NonDefaults"] = g["Observations"] - g["Defaults"]
    g["DR"] = np.where(g["Observations"] > 0, g["Defaults"] / g["Observations"], np.nan)
    g = g.reset_index()

    # x positions + compact labels (bin centers)
    centers = 0.5 * (
        g["bin"].apply(lambda iv: iv.left).to_numpy()
        + g["bin"].apply(lambda iv: iv.right).to_numpy()
    )
    x = np.arange(len(g))
    xticklabels = [f"{c:.2f}" for c in centers]

    # plot
    fig, ax1 = plt.subplots(figsize=(11, 5.5))
    ax1.bar(
        x,
        g["NonDefaults"],
        width=0.85,
        label="Non-defaults",
        edgecolor="white",
        linewidth=0.5,
    )
    ax1.bar(
        x,
        g["Defaults"],
        width=0.85,
        bottom=g["NonDefaults"],
        label="Defaults",
        edgecolor="white",
        linewidth=0.5,
    )
    ax1.set_xlabel(f"{score_col} (low → high)")
    ax1.set_ylabel("Observations")
    ax1.set_xticks(x, xticklabels, rotation=0)
    ax1.grid(axis="y", linestyle=":", linewidth=0.8, alpha=0.6)
    for s in ("top", "right"):
        ax1.spines[s].set_visible(False)

    # DR line (black) on right axis
    ax2 = ax1.twinx()
    ax2.plot(x, g["DR"], color="black", marker="o", linewidth=1.8, label="Default rate")
    ax2.set_ylabel("Default rate")
    ax2.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax2.set_ylim(0, max(0.001, np.nanmax(g["DR"]) * 1.25))

    # legend
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(
        h1 + h2,
        l1 + l2,
        ncols=3,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.12),
        frameon=False,
    )

    plt.title("Score distribution (low → high) with defaults and default rate")
    plt.tight_layout()
    plt.show()

    return g
