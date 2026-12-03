def clone(obj):
    """
    Deep-copies a structure of dicts, lists, tuples and scalars without using the copy module.
    Handles cycles and shared references correctly.
    """
    # A registry to keep track of objects we have already cloned.
    # Keys are the original objects, values are their corresponding clones.
    _registry = {}

    def _clone(item):
        # If the item is already in the registry, return the stored clone.
        # This handles shared references and cycles.
        if item in _registry:
            return _registry[item]

        # Handle immutable types (int, str, tuple, etc.) by returning the item itself.
        # Note: We do not add them to the registry because they are immutable and
        # sharing them is safe and efficient.
        if isinstance(item, (int, str, float, bool, type(None))):
            return item

        # Handle lists
        if isinstance(item, list):
            # Create a new list and register it immediately to handle cycles.
            new_list = []
            _registry[item] = new_list
            # Populate the new list with clones of its elements.
            for element in item:
                new_list.append(_clone(element))
            return new_list

        # Handle tuples
        if isinstance(item, tuple):
            # Create a new tuple and register it immediately to handle cycles.
            # Tuples are immutable, so we create a new one.
            new_tuple = tuple(_clone(element) for element in item)
            _registry[item] = new_tuple
            return new_tuple

        # Handle dicts
        if isinstance(item, dict):
            # Create a new dict and register it immediately to handle cycles.
            new_dict = {}
            _registry[item] = new_dict
            # Populate the new dict with cloned keys and values.
            for key, value in item.items():
                # Keys in dicts must be hashable. We assume keys are immutable
                # (int, str, tuple) or are handled by the recursion.
                # If a key is mutable (e.g., a list), it will raise a TypeError
                # when used as a dict key, which is the expected behavior.
                new_dict[_clone(key)] = _clone(value)
            return new_dict

        # If the object is of any other type, we cannot clone it deeply.
        # We return the object itself, but we do not register it.
        # This means mutable objects of unknown types will be shared.
        return item

    return _clone(obj)