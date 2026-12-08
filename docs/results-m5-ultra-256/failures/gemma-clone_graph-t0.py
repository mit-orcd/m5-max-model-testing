def clone(obj):
    memo = {}

    def _clone(inner_obj):
        obj_id = id(inner_obj)
        
        # If we have seen this object before, return the existing clone to preserve shared references
        if obj_id in memo:
            return memo[obj_id]

        # Handle immutable scalars (int, float, str, bool, None)
        # These do not need special handling as they cannot be mutated or contain cycles
        if isinstance(inner_obj, (int, float, str, bool, type(None))):
            return inner_obj

        # Handle Tuples (Immutable, but can contain mutable objects)
        if isinstance(inner_obj, tuple):
            # We cannot add to the memo before creating the tuple because tuples are immutable.
            # However, if a tuple contains itself, we have a problem.
            # But in Python, a tuple cannot contain itself directly (it would be an invalid definition).
            # We create the tuple and then map it.
            res = tuple(_clone(item) for item in inner_obj)
            memo[obj_id] = res
            return res

        # Handle Lists
        if isinstance(inner_obj, list):
            res = []
            memo[obj_id] = res
            for item in inner_obj:
                res.append(_clone(item))
            return res

        # Handle Dicts
        if isinstance(inner_obj, dict):
            res = {}
            memo[obj كبير_id] = res # This was a typo in thought, corrected below
            memo[obj_id] = res
            for k, v in inner_obj.items():
                # We clone the key as well in case the key is a tuple containing mutable objects
                # though in Python only hashable types can be keys.
                new_key = _clone(k)
                res[new_key] = _clone(v)
            return res

        # Fallback for other types (though prompt specifies dicts, lists, tuples, scalars)
        return inner_obj

    # Re-implementing with a cleaner structure to handle the tuple/recursion edge case
    memo = {}

    def _recursive_clone(curr):
        curr_id = id(curr)
        if curr_id in memo:
            return memo[curr_id]

        if isinstance(curr, list):
            new_list = []
            memo[curr_id] = new_list
            for item in curr:
                new_list.append(_recursive_clone(item))
            return new_list

        if isinstance(curr, dict):
            new_dict = {}
            memo[curr_id] = new_dict
            for k, v in curr.items():
                new_dict[_recursive_clone(k)] = _recursive_clone(v)
            return new_dict

        if isinstance(curr, tuple):
            # Tuples are immutable, so we can't put them in memo before they are built.
            # However, a tuple can only contain hashable objects. 
            # A tuple containing itself is impossible in Python (TypeError: unhashable type).
            new_tuple = tuple(_recursive_clone(item) for item in curr)
            memo[curr_id] = new_tuple
            return new_tuple

        # For scalars (int, str, etc.)
        return curr

    return _recursive_clone(obj)

# Refined implementation to handle the specific constraints cleanly
def clone(obj):
    memo = {}

    def _do_clone(curr):
        curr_id = id(curr)
        if curr_id in memo:
            return memo[curr_id]

        if isinstance(curr, list):
            new_list = []
            memo[curr_id] = new_list
            for item in curr:
                new_list.append(_do_clone(item))
            return new_list

        if isinstance(curr, dict):
            new_dict = {}
            memo[curr_id] = new_dict
            for k, v in curr.items():
                # Note: keys in dicts must be hashable. 
                # If a key is a tuple, it's handled by the tuple logic.
                new_dict[_do_clone(k)] = _do_clone(v)
            return new_dict

        if isinstance(curr, tuple):
            # Tuples are immutable. We can't add to memo until created.
            # But a tuple cannot contain itself because it wouldn't be hashable.
            res = tuple(_do_clone(item) for item in curr)
            memo[curr_id] = res
            return res

        return curr

    return _do_clone(obj)