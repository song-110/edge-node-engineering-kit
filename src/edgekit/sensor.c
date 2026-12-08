#include "edgekit/sensor.h"

#include <string.h>


static edgekit_result validate_sensor(const edgekit_sensor *sensor)
{
    if (sensor == NULL || sensor->ops == NULL) {
        return EDGEKIT_ERR_PARAM;
    }
    if (sensor->id[0] == '\0' || sensor->model[0] == '\0') {
        return EDGEKIT_ERR_PARAM;
    }
    if (sensor->timeout_ms == 0u) {
        return EDGEKIT_ERR_PARAM;
    }
    return EDGEKIT_OK;
}


static void note_result(edgekit_sensor *sensor, edgekit_result result)
{
    if (result == EDGEKIT_OK) {
        sensor->consecutive_errors = 0u;
        sensor->online = true;
        return;
    }

    if (sensor->consecutive_errors < UINT32_MAX) {
        sensor->consecutive_errors++;
    }
    if (sensor->consecutive_errors >= 3u) {
        sensor->online = false;
    }
}


const char *edgekit_result_name(edgekit_result result)
{
    switch (result) {
    case EDGEKIT_OK:
        return "ok";
    case EDGEKIT_ERR_PARAM:
        return "invalid_parameter";
    case EDGEKIT_ERR_TIMEOUT:
        return "timeout";
    case EDGEKIT_ERR_BUS:
        return "bus_error";
    case EDGEKIT_ERR_BUSY:
        return "resource_busy";
    case EDGEKIT_ERR_NOT_INIT:
        return "not_initialized";
    case EDGEKIT_ERR_DEVICE_ID:
        return "device_identity_mismatch";
    case EDGEKIT_ERR_RANGE:
        return "value_out_of_range";
    case EDGEKIT_ERR_IO:
        return "io_error";
    case EDGEKIT_ERR_UNSUPPORTED:
        return "unsupported";
    case EDGEKIT_ERR_STATE:
        return "invalid_state";
    default:
        return "unknown_error";
    }
}


edgekit_result edgekit_sensor_probe(edgekit_sensor *sensor)
{
    edgekit_result result = validate_sensor(sensor);
    if (result != EDGEKIT_OK) {
        return result;
    }
    if (sensor->ops->probe == NULL) {
        return EDGEKIT_ERR_UNSUPPORTED;
    }

    result = sensor->ops->probe(sensor);
    note_result(sensor, result);
    return result;
}


edgekit_result edgekit_sensor_init(edgekit_sensor *sensor)
{
    edgekit_result result = validate_sensor(sensor);
    if (result != EDGEKIT_OK) {
        return result;
    }
    if (sensor->ops->init == NULL) {
        return EDGEKIT_ERR_UNSUPPORTED;
    }

    result = sensor->ops->init(sensor);
    note_result(sensor, result);
    if (result == EDGEKIT_OK) {
        sensor->initialized = true;
    }
    return result;
}


edgekit_result edgekit_sensor_read(
    edgekit_sensor *sensor,
    edgekit_sensor_value *value
)
{
    edgekit_result result;

    if (value == NULL) {
        return EDGEKIT_ERR_PARAM;
    }
    memset(value, 0, sizeof(*value));

    result = validate_sensor(sensor);
    if (result != EDGEKIT_OK) {
        value->status = EDGEKIT_SAMPLE_INVALID;
        value->last_error = result;
        return result;
    }
    if (!sensor->initialized) {
        value->status = EDGEKIT_SAMPLE_INVALID;
        value->last_error = EDGEKIT_ERR_NOT_INIT;
        return EDGEKIT_ERR_NOT_INIT;
    }
    if (sensor->ops->read == NULL) {
        value->status = EDGEKIT_SAMPLE_INVALID;
        value->last_error = EDGEKIT_ERR_UNSUPPORTED;
        return EDGEKIT_ERR_UNSUPPORTED;
    }

    result = sensor->ops->read(sensor, value);
    if (result != EDGEKIT_OK) {
        value->status = EDGEKIT_SAMPLE_INVALID;
        value->last_error = result;
    }
    note_result(sensor, result);
    return result;
}


edgekit_result edgekit_sensor_self_test(edgekit_sensor *sensor)
{
    edgekit_result result = validate_sensor(sensor);
    if (result != EDGEKIT_OK) {
        return result;
    }
    if (!sensor->initialized) {
        return EDGEKIT_ERR_NOT_INIT;
    }
    if (sensor->ops->self_test == NULL) {
        return EDGEKIT_ERR_UNSUPPORTED;
    }

    result = sensor->ops->self_test(sensor);
    note_result(sensor, result);
    return result;
}


edgekit_result edgekit_sensor_deinit(edgekit_sensor *sensor)
{
    edgekit_result result;

    if (sensor == NULL || sensor->ops == NULL) {
        return EDGEKIT_ERR_PARAM;
    }
    if (!sensor->initialized) {
        return EDGEKIT_OK;
    }
    result = EDGEKIT_OK;
    if (sensor->ops->deinit != NULL) {
        result = sensor->ops->deinit(sensor);
    }
    if (result == EDGEKIT_OK) {
        sensor->initialized = false;
        sensor->online = false;
    }
    return result;
}
