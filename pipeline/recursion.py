"""Recursive batch certificate processing."""


def recursive_generate(
    participants,
    seminar,
    output_dir,
    generator,
    generated=None
):

    if generated is None:
        generated = []

    # Base case: No participants remaining

    if not participants:
        return generated

    # Base case: Generate one certificate

    if len(participants) == 1:

        certificate = generator.generate(
            participants[0],
            seminar,
            output_dir
        )

        generated.append(certificate)

        return generated

    # Recursive case: Divide the batch into smaller groups

    midpoint = len(participants) // 2

    recursive_generate(
        participants[:midpoint],
        seminar,
        output_dir,
        generator,
        generated
    )

    recursive_generate(
        participants[midpoint:],
        seminar,
        output_dir,
        generator,
        generated
    )

    return generated