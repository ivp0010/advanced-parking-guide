#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char** cmd){

	if (argc != 2)
		return -1;

	if (strcmp(cmd[1], "start") == 0)
		system("DATABASE_URL='postgresql+psycopg2://app:devpassword@127.0.0.1:5433/images_db' uvicorn main:app --host 0.0.0.0 --port 8000");
	else if (strcmp(cmd[1], "clear_db") == 0)
		system("docker exec images-db-test psql -U app -d images_db -c 'TRUNCATE TABLE images RESTART IDENTITY;'");
	else if (strcmp(cmd[1], "check_db") == 0)
		system("docker exec images-db-test psql -U app -d images_db -c 'SELECT COUNT(*) FROM images;'");
	return 0;
}
