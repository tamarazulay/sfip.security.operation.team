import os
import shutil
import time
import logger as log


# main function
def removeExpired(ignore_list):
    # initializing the count
    deleted_folders_count = 0

    path = os.path.join(os.path.dirname(__file__), 'Files')

    # specify the days
    days = 7

    # converting days to seconds
    # time.time() returns current time in seconds
    seconds = time.time() - (days * 24 * 60 * 60)
    # seconds = time.time() - (days * 60)

    # checking whether the file is present in path or not
    if os.path.exists(path):

        # iterating over each and every folder and file in the path
        for folder in os.listdir(path):

            if folder in ignore_list:
                continue

            # folder path
            folder_path = os.path.join(path, folder)

            # comparing with the days
            if seconds >= get_folder_age(folder_path):
                # invoking the remove_folder function
                if remove_folder(folder_path):
                    deleted_folders_count += 1  # incrementing count
                    log.info(f'Folder {folder} deleted')

    log.info(f"Total folders deleted: {deleted_folders_count}")


def remove_folder(path):
    # removing the folder
    # Verify permissions on all files
    change_permissions(path, 0o777)

    try:
        shutil.rmtree(path)
        return True
    except FileNotFoundError:
        log.exception(f"Directory {path} not found.")
        return False
    except PermissionError:
        log.exception(f"You do not have the required permissions to delete {path}.")
        return False
    except OSError as error:
        log.exception(f"Error: {error} - {path}")
        return False


def get_folder_age(path):
    # getting ctime of the folder
    # time will be in seconds
    ctime = os.stat(path).st_ctime
    return ctime


def change_permissions(path, mode):
    for root, dirs, files in os.walk(path, topdown=False):
        for d in [os.path.join(root, item) for item in dirs]:
            os.chmod(d, mode)
        for file in [os.path.join(root, item) for item in files]:
            os.chmod(file, mode)
