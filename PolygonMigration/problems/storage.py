import os
import shutil
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class BaseStorageProvider(ABC):
    """
    Abstract Storage Interface for migrating test cases to cloud or local storage.
    Preserves file structure: test_cases/{problem_id}/{test_number} and .a
    """
    @abstractmethod
    def upload_test_case(self, problem_id, test_number, input_data, output_data):
        pass

    @abstractmethod
    def delete_test_cases(self, problem_id):
        pass


class LocalStorageProvider(BaseStorageProvider):
    """
    Local filesystem storage provider saving files preserving structure:
    test_cases/{problem_id}/{test_number}   (Input)
    test_cases/{problem_id}/{test_number}.a (Output)
    """
    def __init__(self, base_dir="media"):
        self.base_dir = base_dir

    def upload_test_case(self, problem_id, test_number, input_data, output_data):
        problem_dir = os.path.join(self.base_dir, "test_cases", str(problem_id))
        os.makedirs(problem_dir, exist_ok=True)

        input_file = os.path.join(problem_dir, f"{test_number:02d}")
        output_file = os.path.join(problem_dir, f"{test_number:02d}.a")

        with open(input_file, "w", encoding="utf-8") as f:
            f.write(input_data)

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(output_data)

        logger.info(f"[Local Storage] Saved test case #{test_number} to {input_file} and {output_file}")

    def delete_test_cases(self, problem_id):
        problem_dir = os.path.join(self.base_dir, "test_cases", str(problem_id))
        if os.path.exists(problem_dir):
            shutil.rmtree(problem_dir)
            logger.info(f"[Local Storage] Deleted test cases directory: {problem_dir}")


class AzureStorageProvider(BaseStorageProvider):
    """
    Azure Blob Storage provider wrapper around AzureBlobManager.
    """
    def __init__(self, account_url, tenant_id, client_id, username, password, container_name):
        from problems.AzureTestcase import AzureBlobManager
        if not account_url:
            raise ValueError("AZURE_STORAGE_ACCOUNT_URL is not configured in environment settings.")
        self.container_name = container_name
        self.manager = AzureBlobManager(account_url, tenant_id, client_id, username, password)

    def upload_test_case(self, problem_id, test_number, input_data, output_data):
        self.manager.upload_test_case(self.container_name, problem_id, test_number, input_data, output_data)

    def delete_test_cases(self, problem_id):
        self.manager.empty_blob(self.container_name, problem_id)


def get_storage_provider():
    from django.conf import settings
    provider_type = getattr(settings, 'STORAGE_PROVIDER', 'azure').lower()

    if provider_type == 'azure':
        account_url = getattr(settings, 'AZURE_STORAGE_ACCOUNT_URL', None)
        if not account_url:
            logger.warning("AZURE_STORAGE_ACCOUNT_URL is empty in .env. Falling back to LocalStorageProvider.")
            return LocalStorageProvider()
        return AzureStorageProvider(
            account_url=account_url,
            tenant_id=getattr(settings, 'AZURE_TENANT_ID', ''),
            client_id=getattr(settings, 'AZURE_CLIENT_ID', ''),
            username=getattr(settings, 'AZURE_USERNAME', ''),
            password=getattr(settings, 'AZURE_PASSWORD', ''),
            container_name=getattr(settings, 'AZURE_CONTAINER_NAME', 'testcases')
        )
    else:
        return LocalStorageProvider()
