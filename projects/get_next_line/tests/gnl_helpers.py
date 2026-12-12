"""Helpers shared by the get_next_line tests."""

# Writes content to a temporary file and returns it opened for reading
OPEN_CONTENT = """
static int open_content(const unsigned char *content, size_t size)
{
    char path[] = "/tmp/gnl_test_XXXXXX";
    int fd = mkstemp(path);

    if (fd < 0)
        return -1;

    if (size > 0 && write(fd, content, size) != (ssize_t)size)
    {
        close(fd);
        unlink(path);
        return -1;
    }

    close(fd);
    fd = open(path, O_RDONLY);
    unlink(path);
    return fd;
}
"""


def split_lines(content):
    parts = content.split(b"\n")
    lines = [part + b"\n" for part in parts[:-1]]

    if parts[-1]:
        lines.append(parts[-1])

    return lines
