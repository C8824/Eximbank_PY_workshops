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
                sheet.column_dimensions[get_column_letter(i + pos_shift)].width = (
                    column_width
                )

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
                solver='mip',
            )
            # 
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

        bin_res_df = (
            bn_obj.binning_table.build()
        )  # no teoreticky se může pracovat nějak už s tímhle jako reporty a nezesložiťovat ten kód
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
        elif corr_method == 'pearson':
            corr_m = input_sample.corr(method="pearson")
        elif corr_method == 'kendall':
            corr_m = input_sample.corr(method="kendall")

        ## convert correlation matrix to 'long' table
        corr_m = corr_m.rename_axis('Code_X').reset_index()
        corr_long = pd.melt(
            corr_m,
            id_vars='Code_X',
            var_name='Code_Y',
            value_name='CORR',
        )

        # remove unwanted rows (i.e. rows with same variable and one of duplicate - different order of variables)
        corr_long['Code'] = np.where(
            corr_long['Code_X'] > corr_long['Code_Y'],
            corr_long['Code_X'] + "---" + corr_long['Code_Y'],
            corr_long['Code_Y'] + "---" + corr_long['Code_X'],
        )
        # remove cases with same x and y
        corr_long = corr_long.loc[
            corr_long['Code_X'] != corr_long['Code_Y'],
            ['Code', 'CORR'],
        ]
        # remove duplicate rows
        corr_long = corr_long.drop_duplicates()
        # add absolute value of correlation
        corr_long['CORR_ABS'] = corr_long['CORR'].abs()
        # create again X and Y variable
        corr_long[['Code_X', 'Code_Y']] = corr_long[
            'Code'
        ].str.split("---", expand=True)
        # order by absolute value of correlation
        corr_long.sort_values(
            by='CORR_ABS', ascending=False, inplace=True
        )
    else:
        corr_long = None

    # overall level - maximal p-value
    corr_long = pd.concat(
        [
            corr_long,
            pd.DataFrame(
                [
                    {
                        'Code': 'Overall',
                        'CORR_ABS': corr_long[
                            'CORR_ABS'
                        ].max(),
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
            'Correlation table': corr_long,
            'Correlation matrix': corr_m,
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
        corr_long=corr_res['Correlation table'],
        corr_m=corr_res['Correlation matrix'],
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
                index=['Code', 'Code_X', 'Code_Y'],
                columns=segment,
                values='CORR',
            )

            corr_long_segment = corr_long_segment.loc[
                corr_long_segment['Code'] != 'Overall',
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
            'CORR': '0.0%',
            'CORR_ABS': '0.0%',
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
            'CORR': '0.0%',
            'CORR_ABS': '0.0%',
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
                'CORR': '0.0%',
                'CORR_ABS': '0.0%',
            },
        )

    # remove sheet: Sheet (added by default)
    wb.remove(wb["Sheet"])

    # save excel output
    wb.save("{}/correlation_overview.xlsx".format(output_folder))

    return corr_res['Correlation table']


def identify_correlated_clusters(
    corr_long, corr_m, th_corr=0.7, method="list"
):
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
                (corr_long['Code_X'].isin(var_list))
                | (corr_long['Code_Y'].isin(var_list)),
                ['Code_X', 'Code_Y'],
            ]

            var_list = list(
                set(
                    list(var_list['Code_X'])
                    + list(var_list['Code_Y'])
                )
            )

            # check if model changed
            if set(var_list) != set(var_list_prev):
                changed = True

            if not changed:
                break

        return var_list

    def subset_corr_matrix(corr_matrix, cols, rows):
        cols_to_keep = ['Code_X', 'COL_LABEL', 'GROUP']
        cols_to_keep = [key for key in cols_to_keep if key in corr_matrix.columns]

        cols = list(cols)
        cols = cols_to_keep + cols

        corr_matrix = corr_matrix.loc[
            corr_matrix['Code_X'].isin(rows), cols
        ]

        # sort rows and columns
        corr_matrix.sort_index(axis=0, inplace=True)
        corr_matrix.sort_index(axis=1, inplace=True)

        return corr_matrix

    if method == "list":
        # select pairs with abs. corr above threshold
        corr_long = corr_long.loc[
            (corr_long['CORR_ABS'] >= th_corr)
            & (corr_long['Code'] != 'Overall'),
            :,
        ]
        res_clustr = {}

        selected = []
        var_x = set(corr_long['Code_X'])
        var_y = set(corr_long['Code_Y'])
        not_selected = list(var_x) + list(var_y - var_x)

        # overview of variables
        res_clustr_vars = pd.DataFrame(
            columns=['Code', 'CLUSTER']
        )

        n_clusters = 0

        while len(not_selected) > 0:
            n_clusters += 1

            # select variable
            var_list = not_selected[0]

            var_list = find_correlated_with(var_list=var_list)

            # create cluster
            res_clustr["Cluster {}".format(n_clusters)] = {
                'Cluster variables': var_list,
                'Correlation matrix': subset_corr_matrix(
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
                            'Code': var_list,
                            'CLUSTER': "Cluster {}".format(
                                n_clusters
                            ),
                        }
                    ),
                ]
            )

        # final results
        corr_m_cl = subset_corr_matrix(
            corr_matrix=corr_m,
            cols=res_clustr_vars['Code'],
            rows=res_clustr_vars['Code'],
        )
        corr_m_cl = res_clustr_vars.merge(
            corr_m_cl,
            how="right",
            right_on='Code_X',
            left_on='Code',
        )
        corr_m_cl.sort_values(by='CLUSTER', inplace=True)

        res_clustr = {
            'Overview': {
                'Cluster variables': res_clustr_vars,
                'Correlation matrix': corr_m_cl,
            },
            'Details': res_clustr,
        }

    return res_clustr
